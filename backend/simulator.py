#!/usr/bin/env python3
"""
GreenGuard ESP32 Sensor Simulator
Simulates IoT device sending telemetry via MQTT and responding to commands
"""

import paho.mqtt.client as mqtt
import json
import os
import time
import random
from datetime import datetime, timezone
import threading

# MQTT Configuration
MQTT_BROKER = os.environ.get("MQTT_BROKER", "broker.hivemq.com")  # Free public MQTT broker
MQTT_PORT = int(os.environ.get("MQTT_PORT", "1883"))
MQTT_TOPIC_PREFIX = os.environ.get("MQTT_TOPIC_PREFIX", "greenguard")
MQTT_TOPIC_TELEMETRY = f"{MQTT_TOPIC_PREFIX}/telemetry"
MQTT_TOPIC_COMMAND = f"{MQTT_TOPIC_PREFIX}/command"

# Device Configuration
DEVICE_ID = "ESP32_SIMULATOR_001"

# Sensor simulation state
class PlantState:
    def __init__(self):
        self.soil_moisture = 45.0  # %
        self.temperature = 22.0    # Celsius
        self.humidity = 60.0       # %
        self.light = 12000.0       # lux
        self.pump_active = False
        self.last_irrigation = time.time() - 600  # 10 minutes ago
        self.irrigation_duration = 0
        
    def update_sensors(self):
        """Simulate realistic sensor value changes"""
        # Soil moisture decreases slowly over time
        if not self.pump_active:
            self.soil_moisture -= random.uniform(0.1, 0.3)
            self.soil_moisture = max(10.0, self.soil_moisture)
        else:
            # Moisture increases when watering
            self.soil_moisture += random.uniform(1.0, 2.0)
            self.soil_moisture = min(90.0, self.soil_moisture)
        
        # Temperature varies slightly
        self.temperature += random.uniform(-0.5, 0.5)
        self.temperature = max(15.0, min(35.0, self.temperature))
        
        # Humidity correlates with soil moisture
        self.humidity = 40 + (self.soil_moisture * 0.5) + random.uniform(-5, 5)
        self.humidity = max(20.0, min(95.0, self.humidity))
        
        # Light varies (simulating day/night cycle)
        hour = datetime.now().hour
        if 6 <= hour <= 18:  # Daytime
            self.light = 10000 + random.uniform(-2000, 8000)
        else:  # Nighttime
            self.light = random.uniform(0, 500)
        
        self.light = max(0, self.light)

plant_state = PlantState()
client = None

def on_connect(client, userdata, flags, rc):
    """Callback when connected to MQTT broker"""
    print(f"[✓] Connected to MQTT broker with code {rc}")
    client.subscribe(MQTT_TOPIC_COMMAND)
    print(f"[✓] Subscribed to command topic: {MQTT_TOPIC_COMMAND}")

def on_message(client, userdata, msg):
    """Callback when receiving command from server"""
    try:
        command = json.loads(msg.payload.decode())
        print(f"\n[📥] Received command: {json.dumps(command, indent=2)}")
        
        if command.get('device_id') != DEVICE_ID:
            return  # Command not for this device
        
        action = command.get('action')
        
        if action == 'irrigate':
            duration = command.get('parameters', {}).get('duration', 5)
            start_irrigation(duration)
        elif action == 'stop':
            stop_irrigation()
        elif action == 'set_threshold':
            print(f"[⚙️] Threshold update acknowledged")
        
    except Exception as e:
        print(f"[❌] Error processing command: {e}")

def start_irrigation(duration):
    """Start water pump"""
    global plant_state
    
    # Same limits as the ESP32 firmware
    if not 1 <= duration <= 30:
        duration = max(1, min(30, duration))
    
    # Safety check: min 60 seconds between irrigations
    if time.time() - plant_state.last_irrigation < 60:
        print(f"[⚠️] Irrigation rejected: Too soon after last watering")
        return
    
    plant_state.pump_active = True
    plant_state.irrigation_duration = duration
    plant_state.last_irrigation = time.time()
    
    print(f"[💧] Water pump STARTED for {duration} seconds")
    
    # Schedule pump stop
    threading.Timer(duration, stop_irrigation).start()

def stop_irrigation():
    """Stop water pump"""
    global plant_state
    plant_state.pump_active = False
    print(f"[🛑] Water pump STOPPED")

def publish_telemetry():
    """Publish sensor data to MQTT broker"""
    global plant_state, client
    
    telemetry = {
        "device_id": DEVICE_ID,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "soil_moisture": round(plant_state.soil_moisture, 2),
        "temperature": round(plant_state.temperature, 2),
        "humidity": round(plant_state.humidity, 2),
        "light": round(plant_state.light, 2),
        "pump_status": plant_state.pump_active
    }
    
    # Publish to MQTT
    result = client.publish(MQTT_TOPIC_TELEMETRY, json.dumps(telemetry))
    
    if result.rc == mqtt.MQTT_ERR_SUCCESS:
        print(f"\n[📤] Telemetry published:")
        print(f"  💧 Moisture: {telemetry['soil_moisture']:.1f}%")
        print(f"  🌡️  Temp: {telemetry['temperature']:.1f}°C")
        print(f"  💨 Humidity: {telemetry['humidity']:.1f}%")
        print(f"  ☀️  Light: {telemetry['light']:.0f} lux")
        print(f"  {'🔵' if plant_state.pump_active else '⚪'} Pump: {'ON' if plant_state.pump_active else 'OFF'}")
    else:
        print(f"[❌] Failed to publish telemetry")

def run_simulator():
    """Main simulator loop"""
    global client, plant_state
    
    # Initialize MQTT client
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION1)
    client.on_connect = on_connect
    client.on_message = on_message
    
    print("="*60)
    print("🌱 GreenGuard ESP32 Simulator Starting...")
    print("="*60)
    print(f"Device ID: {DEVICE_ID}")
    print(f"MQTT Broker: {MQTT_BROKER}:{MQTT_PORT}")
    print(f"Telemetry Topic: {MQTT_TOPIC_TELEMETRY}")
    print(f"Command Topic: {MQTT_TOPIC_COMMAND}")
    print("="*60)
    
    try:
        # Connect to MQTT broker
        print(f"\n[🔄] Connecting to MQTT broker...")
        client.connect(MQTT_BROKER, MQTT_PORT, 60)
        client.loop_start()
        
        print(f"\n[✅] Simulator running! Press Ctrl+C to stop\n")
        
        # Main simulation loop
        while True:
            # Update sensor values
            plant_state.update_sensors()
            
            # Publish telemetry every 10 seconds
            publish_telemetry()
            
            time.sleep(10)
            
    except KeyboardInterrupt:
        print("\n\n[👋] Simulator stopping...")
    except Exception as e:
        print(f"\n[❌] Error: {e}")
    finally:
        if client:
            client.loop_stop()
            client.disconnect()
        print("[✓] Disconnected from MQTT broker")
        print("[✓] Simulator stopped\n")

if __name__ == "__main__":
    run_simulator()
