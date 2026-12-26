# 🌱 GreenGuard — IoT Smart Plant Care System

<div align="center">

**An intelligent IoT-based plant monitoring and automated irrigation system**

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](https://opensource.org/licenses/MIT)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110.1-009688.svg)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-19.2.0-61DAFB.svg)](https://reactjs.org/)
[![MongoDB](https://img.shields.io/badge/MongoDB-Ready-47A248.svg)](https://www.mongodb.com/)

</div>

---

## 📋 Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Architecture](#architecture)
- [Hardware Requirements](#hardware-requirements)
- [Software Setup](#software-setup)
- [Quick Start](#quick-start)
- [System Components](#system-components)
- [API Documentation](#api-documentation)
- [Testing & Validation](#testing--validation)
- [Cost Estimation](#cost-estimation)
- [Future Enhancements](#future-enhancements)
- [License](#license)

---

## 🌟 Overview

GreenGuard is a comprehensive IoT smart plant care system that monitors environmental conditions (soil moisture, temperature, humidity, light) and automatically controls irrigation and nutrient supply. The system provides real-time monitoring through a beautiful web dashboard and sends intelligent alerts when plant care is needed.

### Key Highlights

- 🤖 **AI-Powered Recommendations**: Get intelligent plant care advice based on historical sensor data
- 📊 **Real-Time Monitoring**: Beautiful web dashboard with live sensor readings and trends
- 💧 **Smart Irrigation**: Automatic watering based on soil moisture thresholds
- 🔔 **Intelligent Alerts**: Proactive notifications for low moisture, high temperature, or insufficient light
- 🌐 **MQTT Communication**: Reliable IoT messaging protocol for device-to-cloud connectivity
- 📱 **Mobile Responsive**: Access your plant data from any device

---

## ✨ Features

### Core Functionality

- ✅ Real-time sensor monitoring (soil moisture, temperature, humidity, light)
- ✅ Automated irrigation control with safety limits
- ✅ Configurable thresholds and alerts
- ✅ Historical data tracking and visualization
- ✅ Manual override controls
- ✅ Multi-device support
- ✅ AI-powered plant health analysis

### Advanced Features

- 🎨 Beautiful gradient UI with plant-themed design
- 📈 Interactive charts and analytics
- 🔧 Device registration and management
- ⚙️ Customizable threshold configuration
- 🤖 GPT-powered plant care recommendations
- 🌓 Real-time status indicators

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     GreenGuard System                        │
└─────────────────────────────────────────────────────────────┘

┌──────────────┐         ┌──────────────┐         ┌──────────────┐
│   ESP32      │         │  MQTT Broker │         │   FastAPI    │
│   Device     │◄───────►│  (HiveMQ)    │◄───────►│   Backend    │
│              │  MQTT   │              │  MQTT   │              │
│ ┌──────────┐ │         └──────────────┘         │ ┌──────────┐ │
│ │ Sensors  │ │                                   │ │ MongoDB  │ │
│ │  - DHT22 │ │         ┌──────────────┐         │ │ Database │ │
│ │  - Soil  │ │         │   React      │         │ └──────────┘ │
│ │  - Light │ │◄───────►│   Dashboard  │◄───────►│              │
│ │ Moisture │ │   WiFi  │              │   HTTP  │ ┌──────────┐ │
│ └──────────┘ │         └──────────────┘         │ │ AI/LLM   │ │
│              │                                   │ │ Engine   │ │
│ ┌──────────┐ │                                   │ └──────────┘ │
│ │  Relay   │ │                                   │              │
│ │  (Pump)  │ │                                   └──────────────┘
│ └──────────┘ │
└──────────────┘
```

### Data Flow

1. **Sensors → ESP32**: Analog/digital readings from sensors
2. **ESP32 → MQTT**: Publish telemetry as JSON
3. **MQTT → Backend**: Subscribe and process telemetry
4. **Backend → Database**: Store telemetry and generate alerts
5. **Dashboard → Backend**: Fetch data via REST API
6. **Dashboard → MQTT**: Send control commands
7. **Backend → AI**: Analyze data and generate recommendations

---

## 🔧 Hardware Requirements

### Bill of Materials (BOM)

| Component | Quantity | Estimated Cost |
|-----------|----------|----------------|
| ESP32 Development Board | 1 | $8-12 |
| DHT22 Temperature/Humidity Sensor | 1 | $3-5 |
| Capacitive Soil Moisture Sensor | 1 | $2-4 |
| BH1750 Light Sensor | 1 | $2-3 |
| 5V Relay Module | 1 | $1-2 |
| Water Pump (5V/12V) | 1 | $3-8 |
| Peristaltic Pump (Optional) | 1 | $5-10 |
| Jumper Wires | 20pcs | $2 |
| Breadboard | 1 | $2-3 |
| Power Supply (5V 2A) | 1 | $3-5 |
| Water Tubing | 1m | $2 |
| **Total** | | **$33-54** |

### Wiring Diagram

```
ESP32 Pin Connections:
┌─────────────────────────────────────────────────────────────┐
│                                                             │
│  DHT22 Sensor:                                              │
│    VCC  → 3.3V                                              │
│    DATA → GPIO 4                                            │
│    GND  → GND                                               │
│                                                             │
│  Soil Moisture Sensor:                                      │
│    VCC  → 3.3V                                              │
│    AO   → GPIO 34 (ADC1_CH6)                                │
│    GND  → GND                                               │
│                                                             │
│  BH1750 Light Sensor (I2C):                                 │
│    VCC  → 3.3V                                              │
│    SDA  → GPIO 21                                           │
│    SCL  → GPIO 22                                           │
│    GND  → GND                                               │
│                                                             │
│  Relay Module (Water Pump):                                 │
│    VCC  → 5V                                                │
│    IN   → GPIO 5                                            │
│    GND  → GND                                               │
│    COM  → Pump Positive                                     │
│    NO   → Power Supply Positive                             │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## 💻 Software Setup

### Prerequisites

- **Backend**: Python 3.11+, MongoDB
- **Frontend**: Node.js 16+, Yarn
- **ESP32**: Arduino IDE with ESP32 board support

### Backend Installation

```bash
cd backend

# Install dependencies
pip install -r requirements.txt

# Configure environment (edit .env; the AI key is optional)
cp .env.example .env

# Start the API on http://localhost:8001
uvicorn server:app --port 8001
```

### Frontend Installation

```bash
cd frontend

# Install dependencies and point the dashboard at the API
yarn install
cp .env.example .env

# Start development server
yarn start
```

### Arduino/ESP32 Setup

1. **Install Arduino IDE**
   - Download from: https://www.arduino.cc/en/software

2. **Add ESP32 Board Support**
   - Open Arduino IDE → Preferences
   - Add URL: `https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json`
   - Tools → Board → Board Manager → Search "ESP32" → Install

3. **Install Required Libraries**
   - Sketch → Include Library → Manage Libraries
   - Install: `PubSubClient`, `DHT sensor library`, `BH1750`, `ArduinoJson`

4. **Configure and Upload**
   - Open `arduino/greenguard_esp32.ino`
   - Update WiFi credentials
   - Update MQTT broker (if using HiveMQ Cloud)
   - Select Board: ESP32 Dev Module
   - Upload to ESP32

---

## 🚀 Quick Start

### Option 1: Using Python Simulator (No Hardware)

```bash
# Terminal 1: Start Backend
cd backend
uvicorn server:app --port 8001

# Terminal 2: Start Frontend
cd frontend
yarn start

# Terminal 3: Run Simulator
cd backend
python3 simulator.py
```

### Option 2: Using Real ESP32 Hardware

```bash
# 1. Flash ESP32 with Arduino code
# 2. Start Backend
uvicorn server:app --port 8001

# 3. Start Frontend
cd frontend
yarn start

# 4. Register device in dashboard
# Device ID: ESP32_001
```

### Access the Dashboard

Open your browser: `http://localhost:3000`

---

## 📦 System Components

### 1. Backend (FastAPI)

**Location**: `backend/server.py`

**Key Features**:
- MQTT client for device communication
- RESTful API endpoints
- MongoDB data persistence
- Automated alert generation
- AI-powered plant analysis

**API Endpoints**:
```
GET  /api/health              - Health check
POST /api/devices             - Register device
GET  /api/devices             - List all devices
GET  /api/devices/{id}        - Get device details
GET  /api/devices/{id}/telemetry - Get sensor history
GET  /api/devices/{id}/latest - Get latest readings
POST /api/devices/{id}/command - Send control command
GET  /api/devices/{id}/thresholds - Get thresholds
PUT  /api/devices/{id}/thresholds - Update thresholds
GET  /api/devices/{id}/alerts - Get alerts
POST /api/devices/{id}/ai-analysis - Get AI recommendations
```

### 2. Frontend (React)

**Location**: `frontend/src/App.js`

**Features**:
- Real-time sensor visualization
- Interactive charts (Recharts)
- Device management
- Manual control interface
- AI insights panel
- Alert notifications

### 3. Python Simulator

**Location**: `backend/simulator.py`

**Purpose**: Simulate ESP32 device behavior for testing without hardware

**Features**:
- Realistic sensor value generation
- MQTT pub/sub simulation
- Command response simulation
- Irrigation simulation with safety checks

### 4. Arduino Firmware

**Location**: `arduino/greenguard_esp32.ino`

**Features**:
- WiFi connectivity
- MQTT communication
- Sensor reading and publishing
- Relay control for irrigation
- OTA update support (ready)
- Safety mechanisms

---

## 📊 API Documentation

### Register Device

```bash
POST /api/devices
Content-Type: application/json

{
  "device_id": "ESP32_001",
  "device_name": "Basil Plant",
  "plant_type": "Basil",
  "location": "Kitchen Window"
}
```

### Send Control Command

```bash
POST /api/devices/ESP32_001/command
Content-Type: application/json

{
  "action": "irrigate",
  "parameters": {
    "duration": 5
  }
}
```

### Get AI Analysis

```bash
POST /api/devices/ESP32_001/ai-analysis
Content-Type: application/json

{
  "days": 7
}
```

---

## 🧪 Testing & Validation

### Automated Tests (no hardware, database or key needed)

```bash
pip install -r backend/requirements.txt pytest
python -m pytest tests -q
```

### Backend Testing

```bash
# Test health endpoint
curl http://localhost:8001/api/health

# Test device registration
curl -X POST http://localhost:8001/api/devices \
  -H "Content-Type: application/json" \
  -d '{"device_id":"TEST_001","device_name":"Test Plant","plant_type":"Basil","location":"Lab"}'

# Test command
curl -X POST http://localhost:8001/api/devices/TEST_001/command \
  -H "Content-Type: application/json" \
  -d '{"action":"irrigate","parameters":{"duration":5}}'
```

### Simulator Testing

```bash
# Run simulator
python3 backend/simulator.py

# Expected output:
# - Connection to MQTT broker
# - Periodic telemetry publishing
# - Command reception and response
```

### Frontend Testing

1. Open dashboard at `http://localhost:3000`
2. Register a device
3. Verify sensor data updates
4. Test manual irrigation control
5. Check alert notifications
6. Run AI analysis

---

## 💰 Cost Estimation

### Hardware Cost: $33-54

### Software/Cloud Cost:

| Service | Tier | Monthly Cost |
|---------|------|-------------|
| MongoDB Atlas | Free (M0) | $0 |
| HiveMQ Cloud | Free | $0 |
| Emergent LLM API | Pay-per-use | ~$0.50-2 |
| Hosting (Optional) | Varies | $5-20 |
| **Total** | | **$0.50-22** |

### Total Project Cost: $33-76 (One-time + Monthly)

---

## 🔮 Future Enhancements

### Phase 1 (Immediate)
- [ ] SMS/Push notifications via Twilio/FCM
- [ ] Multiple plant profiles with care schedules
- [ ] Export reports as PDF
- [ ] Historical data export (CSV)

### Phase 2 (Short-term)
- [ ] Mobile app (React Native)
- [ ] OTA firmware updates
- [ ] Multi-sensor node support
- [ ] Weather API integration
- [ ] Soil pH sensor integration

### Phase 3 (Long-term)
- [ ] Machine learning for predictive watering
- [ ] Computer vision for plant disease detection
- [ ] Integration with smart home systems (Google Home, Alexa)
- [ ] Community plant care knowledge base
- [ ] Automated nutrient dosing

---

## 🌐 MQTT Broker Configuration

### Public Test Broker (Default)

```
Broker: broker.hivemq.com
Port: 1883
Username: None
Password: None
Topics:
  - greenguard/telemetry (publish)
  - greenguard/command (subscribe)
```

> ⚠️ This broker is open to everyone. Set your own `MQTT_TOPIC_PREFIX` in `backend/.env` and in the ESP32 sketch, or strangers can read your data and switch your pump. For real use, take a private broker.

### HiveMQ Cloud (Recommended for Production)

1. Sign up at: https://www.hivemq.com/mqtt-cloud-broker/
2. Create a free cluster
3. Get credentials
4. Update in ESP32 code and backend:

```cpp
// ESP32
const char* MQTT_BROKER = "your-cluster.hivemq.cloud";
const char* MQTT_USER = "your-username";
const char* MQTT_PASS = "your-password";
```

```bash
# backend/.env
MQTT_BROKER=your-cluster.hivemq.cloud
MQTT_USERNAME=your-username
MQTT_PASSWORD=your-password
```

---

## 📚 Academic Documentation

### Abstract

This project presents GreenGuard, an IoT-based smart plant care system designed to automate plant monitoring and irrigation. The system employs ESP32 microcontroller with multiple sensors (DHT22, capacitive soil moisture, BH1750) to collect environmental data, which is transmitted via MQTT protocol to a cloud backend. A machine learning-powered analysis engine provides intelligent recommendations for optimal plant care. The system demonstrates significant potential in reducing water consumption while improving plant health through data-driven decision making.

### Problem Statement

Conventional plant care relies on manual observation and scheduled watering, often resulting in:
- Over/under-watering
- Energy and water waste
- Plant stress and reduced yield
- Lack of data-driven insights

### Objectives

1. Develop an IoT system for real-time plant health monitoring
2. Implement automated irrigation based on soil moisture thresholds
3. Create an intuitive web dashboard for remote monitoring
4. Integrate AI for intelligent plant care recommendations
5. Ensure system scalability and cost-effectiveness

### Methodology

**Hardware Design**:
- Sensor selection based on accuracy and cost
- Power-efficient ESP32 microcontroller
- Relay-based pump control with safety mechanisms

**Software Architecture**:
- MQTT for lightweight, reliable communication
- FastAPI for high-performance REST API
- React for responsive UI
- MongoDB for flexible data storage

**AI Integration**:
- GPT-4o-mini for natural language recommendations
- Historical data analysis
- Anomaly detection

### Results

- Sensor readings are published every 10 seconds and shown on the dashboard
- Automatic watering runs when soil moisture drops below the set minimum, for at most 30 seconds and at most once a minute
- Several devices can report to one dashboard
- Water saving, uptime and quality of the AI advice have **not been measured yet**

---

## 📄 License

MIT License - See LICENSE file for details

---

## 👨‍💻 Support

For issues, questions, or contributions:
Open an issue on this repository.

---

<div align="center">

**Built with ❤️ for healthier plants and a greener planet 🌍**

[⬆ Back to Top](#-greenguard--iot-smart-plant-care-system)

</div>
