from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from motor.motor_asyncio import AsyncIOMotorClient
from datetime import datetime, timezone, timedelta
from typing import List, Optional, Dict, Any
import os
import asyncio
import json
from dotenv import load_dotenv
import paho.mqtt.client as mqtt
import uuid

load_dotenv()

app = FastAPI(title="GreenGuard IoT API")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in os.environ.get("CORS_ORIGINS", "*").split(",") if o.strip()],
    allow_credentials=False,  # the API uses no cookies, and "*" is not valid with credentials
    allow_methods=["*"],
    allow_headers=["*"],
)

# MongoDB
MONGO_URL = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
client = AsyncIOMotorClient(MONGO_URL)
db = client[os.environ.get('DB_NAME', 'greenguard')]

# MQTT Configuration
MQTT_BROKER = os.environ.get("MQTT_BROKER", "broker.hivemq.com")  # Public test broker
MQTT_PORT = int(os.environ.get("MQTT_PORT", "1883"))
MQTT_USERNAME = os.environ.get("MQTT_USERNAME")
MQTT_PASSWORD = os.environ.get("MQTT_PASSWORD")
MQTT_TOPIC_PREFIX = os.environ.get("MQTT_TOPIC_PREFIX", "greenguard")
MQTT_TOPIC_TELEMETRY = f"{MQTT_TOPIC_PREFIX}/telemetry"
MQTT_TOPIC_COMMAND = f"{MQTT_TOPIC_PREFIX}/command"

mqtt_client = None
main_loop = None  # FastAPI's event loop; the database client may only be used on it

# LLM for AI insights
EMERGENT_LLM_KEY = os.environ.get('EMERGENT_LLM_KEY')

# Pydantic Models
class DeviceRegistration(BaseModel):
    device_id: str
    device_name: str
    plant_type: Optional[str] = "Unknown"
    location: Optional[str] = "Indoor"

class Device(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    device_id: str
    device_name: str
    plant_type: str
    location: str
    registered_at: str
    last_seen: Optional[str] = None
    status: str = "offline"
    
    class Config:
        json_schema_extra = {
            "example": {
                "device_id": "ESP32_001",
                "device_name": "Basil Plant",
                "plant_type": "Basil",
                "location": "Kitchen Window"
            }
        }

class Telemetry(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    device_id: str
    timestamp: str
    soil_moisture: float  # 0-100%
    temperature: Optional[float] = None  # Celsius; None when the DHT22 read failed
    humidity: Optional[float] = None     # 0-100%; None when the DHT22 read failed
    light: float          # Lux
    pump_status: bool = False
    
class Command(BaseModel):
    device_id: Optional[str] = None  # the id in the URL is the one used
    action: str  # irrigate, stop, set_threshold
    parameters: Optional[Dict[str, Any]] = None

class Alert(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    device_id: str
    alert_type: str  # low_moisture, high_temp, low_light
    message: str
    severity: str  # info, warning, critical
    timestamp: str
    resolved: bool = False

class ThresholdConfig(BaseModel):
    device_id: str
    min_moisture: float = 30.0
    max_moisture: float = 70.0
    min_temp: float = 15.0
    max_temp: float = 30.0
    min_light: float = 5000.0
    auto_irrigate: bool = True

class AIAnalysisRequest(BaseModel):
    device_id: str
    days: int = 7

# MQTT Callbacks
def on_connect(client, userdata, flags, rc):
    print(f"Connected to MQTT broker with code {rc}")
    client.subscribe(MQTT_TOPIC_TELEMETRY)

def on_message(client, userdata, msg):
    try:
        payload = json.loads(msg.payload.decode())
        # Paho calls this from its own thread. Hand the work to FastAPI's loop: the
        # Motor client is bound to it, and a new loop per message breaks it.
        asyncio.run_coroutine_threadsafe(process_telemetry(payload), main_loop)
    except Exception as e:
        print(f"Error processing MQTT message: {e}")

async def process_telemetry(data: dict):
    """Process incoming telemetry data"""
    try:
        telemetry = Telemetry(
            device_id=data.get('device_id'),
            timestamp=datetime.now(timezone.utc).isoformat(),
            soil_moisture=data.get('soil_moisture', 0),
            temperature=data.get('temperature'),
            humidity=data.get('humidity'),
            light=data.get('light', 0),
            pump_status=data.get('pump_status', False)
        )
        
        # Store telemetry
        await db.telemetry.insert_one(telemetry.dict())
        
        # Update device last_seen
        await db.devices.update_one(
            {"device_id": telemetry.device_id},
            {"$set": {"last_seen": telemetry.timestamp, "status": "online"}}
        )
        
        # Check thresholds and generate alerts
        await check_thresholds(telemetry)
        
    except Exception as e:
        print(f"Error processing telemetry: {e}")

async def check_thresholds(telemetry: Telemetry):
    """Check sensor values against thresholds and create alerts"""
    config = await db.thresholds.find_one({"device_id": telemetry.device_id})
    
    if not config:
        # Set default thresholds
        config = ThresholdConfig(device_id=telemetry.device_id).dict()
        await db.thresholds.insert_one(config)
    
    alerts = []
    
    # Low moisture check
    if telemetry.soil_moisture < config.get('min_moisture', 30):
        alert = Alert(
            device_id=telemetry.device_id,
            alert_type="low_moisture",
            message=f"🚨 Low soil moisture detected: {telemetry.soil_moisture:.1f}% (min: {config.get('min_moisture')}%)",
            severity="warning",
            timestamp=datetime.now(timezone.utc).isoformat()
        )
        alerts.append(alert)
        
        # Auto-irrigate if enabled
        if config.get('auto_irrigate', True):
            mqtt_client.publish(MQTT_TOPIC_COMMAND, json.dumps({
                "device_id": telemetry.device_id,
                "action": "irrigate",
                "parameters": {"duration": 5}
            }))
    
    # High temperature check
    if telemetry.temperature is not None and telemetry.temperature > config.get('max_temp', 30):
        alert = Alert(
            device_id=telemetry.device_id,
            alert_type="high_temp",
            message=f"🌡️ High temperature detected: {telemetry.temperature:.1f}°C (max: {config.get('max_temp')}°C)",
            severity="warning",
            timestamp=datetime.now(timezone.utc).isoformat()
        )
        alerts.append(alert)
    
    # Low light check
    if telemetry.light < config.get('min_light', 5000):
        alert = Alert(
            device_id=telemetry.device_id,
            alert_type="low_light",
            message=f"💡 Low light detected: {telemetry.light:.0f} lux (min: {config.get('min_light')} lux)",
            severity="info",
            timestamp=datetime.now(timezone.utc).isoformat()
        )
        alerts.append(alert)
    
    # Insert alerts
    for alert in alerts:
        await db.alerts.insert_one(alert.dict())

@app.on_event("startup")
async def startup_event():
    global mqtt_client, main_loop
    main_loop = asyncio.get_running_loop()
    
    # Initialize MQTT
    mqtt_client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION1)
    if MQTT_USERNAME:
        mqtt_client.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)
    mqtt_client.on_connect = on_connect
    mqtt_client.on_message = on_message
    
    try:
        mqtt_client.connect(MQTT_BROKER, MQTT_PORT, 60)
        mqtt_client.loop_start()
        print("MQTT client started")
    except Exception as e:
        print(f"Failed to connect to MQTT broker: {e}")

@app.on_event("shutdown")
async def shutdown_event():
    if mqtt_client:
        mqtt_client.loop_stop()
        mqtt_client.disconnect()

# API Endpoints
@app.get("/api/health")
async def health_check():
    return {
        "status": "healthy",
        "mqtt_connected": mqtt_client.is_connected() if mqtt_client else False,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }

@app.post("/api/devices", response_model=Device)
async def register_device(device: DeviceRegistration):
    # Check if device exists
    existing = await db.devices.find_one({"device_id": device.device_id})
    if existing:
        raise HTTPException(status_code=400, detail="Device already registered")
    
    new_device = Device(
        device_id=device.device_id,
        device_name=device.device_name,
        plant_type=device.plant_type,
        location=device.location,
        registered_at=datetime.now(timezone.utc).isoformat()
    )
    
    await db.devices.insert_one(new_device.dict())
    return new_device

@app.get("/api/devices", response_model=List[Device])
async def get_devices():
    devices = await db.devices.find().to_list(length=None)
    return [Device(**device) for device in devices]

@app.get("/api/devices/{device_id}", response_model=Device)
async def get_device(device_id: str):
    device = await db.devices.find_one({"device_id": device_id})
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    return Device(**device)

@app.get("/api/devices/{device_id}/telemetry")
async def get_telemetry(device_id: str, limit: int = 100):
    telemetry = await db.telemetry.find(
        {"device_id": device_id}
    ).sort("timestamp", -1).limit(limit).to_list(length=None)
    
    return [Telemetry(**t) for t in telemetry]

@app.get("/api/devices/{device_id}/latest")
async def get_latest_telemetry(device_id: str):
    telemetry = await db.telemetry.find_one(
        {"device_id": device_id},
        sort=[("timestamp", -1)]
    )
    
    if not telemetry:
        raise HTTPException(status_code=404, detail="No telemetry data found")
    
    return Telemetry(**telemetry)

@app.post("/api/devices/{device_id}/command")
async def send_command(device_id: str, command: Command):
    # Publish command to MQTT
    if not mqtt_client or not mqtt_client.is_connected():
        raise HTTPException(status_code=503, detail="MQTT broker not connected")
    
    command_data = {
        "device_id": device_id,
        "action": command.action,
        "parameters": command.parameters or {},
        "timestamp": datetime.now(timezone.utc).isoformat()
    }
    
    mqtt_client.publish(MQTT_TOPIC_COMMAND, json.dumps(command_data))
    
    return {"status": "command_sent", "command": command_data}

@app.get("/api/devices/{device_id}/thresholds")
async def get_thresholds(device_id: str):
    config = await db.thresholds.find_one({"device_id": device_id}, {"_id": 0})
    
    if not config:
        config = ThresholdConfig(device_id=device_id).dict()
        await db.thresholds.insert_one(config)
        # Return the config without _id
        config.pop("_id", None)
    
    return config

@app.put("/api/devices/{device_id}/thresholds")
async def update_thresholds(device_id: str, config: ThresholdConfig):
    config.device_id = device_id
    
    await db.thresholds.update_one(
        {"device_id": device_id},
        {"$set": config.dict()},
        upsert=True
    )
    
    return {"status": "updated", "config": config}

@app.get("/api/devices/{device_id}/alerts")
async def get_alerts(device_id: str, resolved: Optional[bool] = None):
    query = {"device_id": device_id}
    if resolved is not None:
        query["resolved"] = resolved
    
    alerts = await db.alerts.find(query).sort("timestamp", -1).limit(50).to_list(length=None)
    return [Alert(**alert) for alert in alerts]

@app.put("/api/alerts/{alert_id}/resolve")
async def resolve_alert(alert_id: str):
    result = await db.alerts.update_one(
        {"id": alert_id},
        {"$set": {"resolved": True}}
    )
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Alert not found")
    
    return {"status": "resolved"}

@app.post("/api/devices/{device_id}/ai-analysis")
async def get_ai_analysis(device_id: str, request: AIAnalysisRequest):
    """Get AI-powered plant care recommendations"""
    if not EMERGENT_LLM_KEY:
        raise HTTPException(status_code=503, detail="AI analysis is off: set EMERGENT_LLM_KEY in backend/.env")
    try:
        # Imported here so the rest of the API runs without this package
        from emergentintegrations.llm.chat import LlmChat, UserMessage

        # Get recent telemetry
        days_ago = datetime.now(timezone.utc) - timedelta(days=request.days)
        telemetry = await db.telemetry.find(
            {"device_id": device_id, "timestamp": {"$gte": days_ago.isoformat()}}
        ).sort("timestamp", -1).to_list(length=None)
        
        if not telemetry:
            raise HTTPException(status_code=404, detail="No telemetry data found")
        
        # Get device info
        device = await db.devices.find_one({"device_id": device_id})
        if not device:
            raise HTTPException(status_code=404, detail="Device not found")
        
        # Calculate averages
        avg_moisture = sum(t['soil_moisture'] for t in telemetry) / len(telemetry)
        temps = [t['temperature'] for t in telemetry if t.get('temperature') is not None]
        humidities = [t['humidity'] for t in telemetry if t.get('humidity') is not None]
        avg_temp = sum(temps) / len(temps) if temps else 0.0
        avg_humidity = sum(humidities) / len(humidities) if humidities else 0.0
        avg_light = sum(t['light'] for t in telemetry) / len(telemetry)
        
        # Get recent alerts
        alerts = await db.alerts.find(
            {"device_id": device_id, "resolved": False}
        ).to_list(length=None)
        
        # Prepare prompt for AI
        analysis_prompt = f"""You are an expert botanist and IoT plant care specialist. Analyze the following plant health data and provide actionable recommendations.

Plant Information:
- Type: {device.get('plant_type', 'Unknown')}
- Location: {device.get('location', 'Unknown')}
- Monitoring Period: Last {request.days} days

Average Sensor Readings:
- Soil Moisture: {avg_moisture:.1f}%
- Temperature: {avg_temp:.1f}°C
- Humidity: {avg_humidity:.1f}%
- Light: {avg_light:.0f} lux

Active Alerts: {len(alerts)}
{chr(10).join([f"- {a.get('message', '')}" for a in alerts[:3]])}

Provide:
1. Overall plant health status (Excellent/Good/Fair/Poor)
2. Top 3 actionable recommendations
3. Potential issues to watch for
4. Optimal care schedule

Keep the response concise, practical, and easy to understand."""
        
        # Call LLM
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=f"greenguard_{device_id}",
            system_message="You are an expert botanist providing plant care advice based on IoT sensor data. Be concise and practical."
        ).with_model("openai", "gpt-4o-mini")
        
        user_message = UserMessage(text=analysis_prompt)
        ai_response = await chat.send_message(user_message)
        
        return {
            "device_id": device_id,
            "analysis_period": f"Last {request.days} days",
            "statistics": {
                "avg_moisture": round(avg_moisture, 1),
                "avg_temperature": round(avg_temp, 1),
                "avg_humidity": round(avg_humidity, 1),
                "avg_light": round(avg_light, 0)
            },
            "active_alerts": len(alerts),
            "ai_recommendations": ai_response,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
    except HTTPException:
        raise  # keep the 404s above as 404s
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI analysis failed: {str(e)}")

@app.get("/api/statistics")
async def get_statistics():
    """Get overall system statistics"""
    total_devices = await db.devices.count_documents({})
    online_devices = await db.devices.count_documents({"status": "online"})
    total_alerts = await db.alerts.count_documents({"resolved": False})
    total_readings = await db.telemetry.count_documents({})
    
    return {
        "total_devices": total_devices,
        "online_devices": online_devices,
        "active_alerts": total_alerts,
        "total_readings": total_readings
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
