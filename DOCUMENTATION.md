# GreenGuard — Complete Technical Documentation

## Table of Contents

1. [System Overview](#system-overview)
2. [Architecture Details](#architecture-details)
3. [Database Schema](#database-schema)
4. [MQTT Protocol](#mqtt-protocol)
5. [API Reference](#api-reference)
6. [Sensor Specifications](#sensor-specifications)
7. [Safety Mechanisms](#safety-mechanisms)
8. [Troubleshooting](#troubleshooting)
9. [Development Guide](#development-guide)

---

## 1. System Overview

### Technology Stack

**Edge Layer**:
- Hardware: ESP32, DHT22, Capacitive Soil Moisture, BH1750
- Firmware: Arduino (C++)
- Communication: WiFi, MQTT

**Cloud Layer**:
- Backend: FastAPI (Python 3.11)
- Database: MongoDB (Motor async driver)
- Message Broker: MQTT (HiveMQ)
- AI: OpenAI GPT-4o-mini (via Emergent LLM)

**Application Layer**:
- Frontend: React 19.2
- Charts: Recharts
- Styling: Tailwind CSS
- HTTP Client: Axios

---

## 2. Architecture Details

### Communication Flow

```
ESP32 Device
    ↓ (publish telemetry)
MQTT Broker
    ↓ (subscribe)
FastAPI Backend
    ↓ (process & store)
MongoDB
    ↑ (query data)
React Dashboard
    ↓ (send command)
FastAPI Backend
    ↓ (publish command)
MQTT Broker
    ↓ (subscribe)
ESP32 Device
```

### Data Models

#### Device
```python
{
  "id": "uuid",
  "device_id": "ESP32_001",
  "device_name": "Basil Plant",
  "plant_type": "Basil",
  "location": "Kitchen",
  "registered_at": "2025-01-15T10:00:00Z",
  "last_seen": "2025-01-15T10:30:00Z",
  "status": "online"
}
```

#### Telemetry
```python
{
  "id": "uuid",
  "device_id": "ESP32_001",
  "timestamp": "2025-01-15T10:30:00Z",
  "soil_moisture": 45.2,
  "temperature": 22.5,
  "humidity": 65.3,
  "light": 12000,
  "pump_status": false
}
```

#### Alert
```python
{
  "id": "uuid",
  "device_id": "ESP32_001",
  "alert_type": "low_moisture",
  "message": "Low soil moisture: 28%",
  "severity": "warning",
  "timestamp": "2025-01-15T10:30:00Z",
  "resolved": false
}
```

---

## 3. Database Schema

### Collections

**devices**:
```javascript
{
  _id: ObjectId,
  id: String (UUID),
  device_id: String (unique, indexed),
  device_name: String,
  plant_type: String,
  location: String,
  registered_at: ISODate,
  last_seen: ISODate,
  status: String
}
```

**telemetry**:
```javascript
{
  _id: ObjectId,
  id: String (UUID),
  device_id: String (indexed),
  timestamp: ISODate (indexed),
  soil_moisture: Number,
  temperature: Number,
  humidity: Number,
  light: Number,
  pump_status: Boolean
}
```

**thresholds**:
```javascript
{
  _id: ObjectId,
  device_id: String (unique, indexed),
  min_moisture: Number,
  max_moisture: Number,
  min_temp: Number,
  max_temp: Number,
  min_light: Number,
  auto_irrigate: Boolean
}
```

**alerts**:
```javascript
{
  _id: ObjectId,
  id: String (UUID),
  device_id: String (indexed),
  alert_type: String,
  message: String,
  severity: String,
  timestamp: ISODate (indexed),
  resolved: Boolean (indexed)
}
```

### Indexes

```javascript
db.devices.createIndex({ "device_id": 1 }, { unique: true })
db.telemetry.createIndex({ "device_id": 1, "timestamp": -1 })
db.thresholds.createIndex({ "device_id": 1 }, { unique: true })
db.alerts.createIndex({ "device_id": 1, "resolved": 1, "timestamp": -1 })
```

---

## 4. MQTT Protocol

### Topics

**Telemetry** (Device → Cloud):
- Topic: `greenguard/telemetry`
- QoS: 0 (At most once)
- Retained: false

**Commands** (Cloud → Device):
- Topic: `greenguard/command`
- QoS: 1 (At least once)
- Retained: false

### Message Formats

**Telemetry Message**:
```json
{
  "device_id": "ESP32_001",
  "timestamp": "2025-01-15T10:30:00Z",
  "soil_moisture": 45.2,
  "temperature": 22.5,
  "humidity": 65.3,
  "light": 12000,
  "pump_status": false
}
```

**Command Messages**:

*Irrigate Command*:
```json
{
  "device_id": "ESP32_001",
  "action": "irrigate",
  "parameters": {
    "duration": 5
  },
  "timestamp": "2025-01-15T10:30:00Z"
}
```

*Stop Command*:
```json
{
  "device_id": "ESP32_001",
  "action": "stop",
  "timestamp": "2025-01-15T10:30:00Z"
}
```

*Set Threshold Command*:
```json
{
  "device_id": "ESP32_001",
  "action": "set_threshold",
  "parameters": {
    "min_moisture": 30,
    "max_moisture": 70,
    "auto_irrigate": true
  },
  "timestamp": "2025-01-15T10:30:00Z"
}
```

---

## 5. API Reference

### Base URL
```
http://localhost:8001
```

### Endpoints

#### Health Check
```http
GET /api/health
```

**Response**:
```json
{
  "status": "healthy",
  "mqtt_connected": true,
  "timestamp": "2025-01-15T10:30:00Z"
}
```

#### Register Device
```http
POST /api/devices
Content-Type: application/json

{
  "device_id": "ESP32_001",
  "device_name": "Basil Plant",
  "plant_type": "Basil",
  "location": "Kitchen"
}
```

#### Get Devices
```http
GET /api/devices
```

#### Get Device Details
```http
GET /api/devices/{device_id}
```

#### Get Telemetry History
```http
GET /api/devices/{device_id}/telemetry?limit=50
```

#### Get Latest Reading
```http
GET /api/devices/{device_id}/latest
```

#### Send Command
```http
POST /api/devices/{device_id}/command
Content-Type: application/json

{
  "device_id": "ESP32_001",
  "action": "irrigate",
  "parameters": {"duration": 5}
}
```

#### Get/Update Thresholds
```http
GET /api/devices/{device_id}/thresholds
PUT /api/devices/{device_id}/thresholds
```

#### Get Alerts
```http
GET /api/devices/{device_id}/alerts?resolved=false
```

#### AI Analysis
```http
POST /api/devices/{device_id}/ai-analysis
Content-Type: application/json

{
  "device_id": "ESP32_001",
  "days": 7
}
```

---

## 6. Sensor Specifications

### DHT22 (Temperature & Humidity)
- Range: -40°C to 80°C, 0-100% RH
- Accuracy: ±0.5°C, ±2% RH
- Sampling: 0.5 Hz (once every 2 seconds)

### Capacitive Soil Moisture
- Range: 0-100% (calibrated)
- Output: Analog (0-3.3V on ESP32)
- Corrosion resistant

### BH1750 (Light Sensor)
- Range: 1-65535 lux
- Resolution: 1 lux
- Interface: I2C
- Accuracy: ±20%

---

## 7. Safety Mechanisms

### Irrigation Safety

1. **Minimum Interval**: 60 seconds between irrigations
2. **Maximum Duration**: 30 seconds per irrigation
3. **Auto-stop**: Pump stops after configured duration
4. **Manual Override**: Emergency stop available

### Error Handling

1. **Sensor Failures**: Default to safe values, log error
2. **MQTT Disconnect**: Automatic reconnection with exponential backoff
3. **WiFi Loss**: Reconnect and resume operation
4. **Invalid Commands**: Rejected with error message

---

## 8. Troubleshooting

### Common Issues

**ESP32 not connecting to WiFi**:
- Check SSID/password
- Verify 2.4GHz network (ESP32 doesn't support 5GHz)
- Check WiFi signal strength

**MQTT connection failed**:
- Verify broker URL and port
- Check credentials (if using HiveMQ Cloud)
- Ensure firewall allows MQTT (port 1883)

**Sensors reading zero**:
- Check wiring
- Verify power supply (3.3V for sensors)
- Test with multimeter

**Dashboard not updating**:
- Check backend is running
- Verify MQTT broker connection
- Check browser console for errors

### Debug Commands

```bash
# Check backend logs
tail -f /var/log/supervisor/backend.*.log

# Check MQTT connectivity
mosquitto_sub -h broker.hivemq.com -t greenguard/telemetry -v

# Test API
curl http://localhost:8001/api/health
```

---

## 9. Development Guide

### Adding New Sensors

1. **Hardware**: Connect sensor to ESP32
2. **Firmware**: Add reading function in Arduino code
3. **Data Model**: Update telemetry schema
4. **Backend**: Add field to Telemetry model
5. **Frontend**: Add visualization component

### Extending AI Features

```python
# In server.py
@app.post("/api/custom-analysis")
async def custom_analysis():
    chat = LlmChat(
        api_key=EMERGENT_LLM_KEY,
        session_id="custom",
        system_message="Your custom prompt"
    ).with_model("openai", "gpt-4o-mini")
    
    response = await chat.send_message(UserMessage(text="..."))
    return {"result": response}
```

### Contributing

1. Fork the repository
2. Create feature branch
3. Make changes
4. Test thoroughly
5. Submit pull request

---

**End of Technical Documentation**
