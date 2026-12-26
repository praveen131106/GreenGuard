/*
 * GreenGuard ESP32 Smart Plant Care System
 * 
 * Hardware Connections:
 * - DHT22: Data Pin -> GPIO 4
 * - Soil Moisture: Analog -> GPIO 34 (ADC1_CH6)
 * - BH1750: SDA -> GPIO 21, SCL -> GPIO 22 (I2C)
 * - Relay (Pump): Control -> GPIO 5
 * 
 * Libraries Required:
 * - WiFi.h (built-in)
 * - PubSubClient (MQTT)
 * - DHT sensor library
 * - BH1750 library
 * - ArduinoJson
 * 
 * Author: GreenGuard Team
 * Version: 1.0.0
 */

#include <WiFi.h>
#include <PubSubClient.h>
#include <DHT.h>
#include <Wire.h>
#include <BH1750.h>
#include <ArduinoJson.h>

// ======================== CONFIGURATION ========================

// WiFi Credentials
const char* WIFI_SSID = "YOUR_WIFI_SSID";
const char* WIFI_PASSWORD = "YOUR_WIFI_PASSWORD";

// MQTT Configuration
const char* MQTT_BROKER = "broker.hivemq.com";  // Replace with HiveMQ Cloud if using
const int MQTT_PORT = 1883;
const char* MQTT_CLIENT_ID = "ESP32_001";
// The public broker is open to everyone. Change "greenguard" to your own prefix
// (the same one as MQTT_TOPIC_PREFIX in backend/.env) so strangers cannot run your pump.
const char* MQTT_TOPIC_TELEMETRY = "greenguard/telemetry";
const char* MQTT_TOPIC_COMMAND = "greenguard/command";

// Device ID
const char* DEVICE_ID = "ESP32_001";

// Pin Definitions
#define DHT_PIN 4
#define DHT_TYPE DHT22
#define SOIL_MOISTURE_PIN 34
#define RELAY_PIN 5

// Sensor Reading Interval (milliseconds)
#define SENSOR_INTERVAL 10000  // 10 seconds

// Safety Limits
#define MIN_IRRIGATION_INTERVAL 60000  // 60 seconds minimum between irrigations
#define MAX_IRRIGATION_DURATION 30000   // 30 seconds maximum irrigation

// ======================== GLOBAL OBJECTS ========================

WiFiClient espClient;
PubSubClient mqttClient(espClient);
DHT dht(DHT_PIN, DHT_TYPE);
BH1750 lightMeter;

// State Variables
unsigned long lastSensorRead = 0;
unsigned long lastIrrigation = 0;
unsigned long irrigationStartTime = 0;
unsigned long irrigationDuration = 0;
bool pumpActive = false;

// Thresholds (can be updated via MQTT)
float minMoisture = 30.0;
float maxMoisture = 70.0;
bool autoIrrigate = true;

// ======================== SETUP ========================

void setup() {
  Serial.begin(115200);
  delay(1000);
  
  Serial.println("\n\n================================");
  Serial.println("🌱 GreenGuard ESP32 Starting...");
  Serial.println("================================");
  Serial.print("Device ID: ");
  Serial.println(DEVICE_ID);
  
  // Initialize GPIO
  pinMode(RELAY_PIN, OUTPUT);
  digitalWrite(RELAY_PIN, LOW);
  
  // Initialize Sensors
  Serial.println("\n[⚙️] Initializing sensors...");
  dht.begin();
  
  Wire.begin();
  if (lightMeter.begin(BH1750::CONTINUOUS_HIGH_RES_MODE)) {
    Serial.println("[✓] BH1750 light sensor initialized");
  } else {
    Serial.println("[❌] BH1750 initialization failed");
  }
  
  // Connect to WiFi
  connectWiFi();
  
  // Configure MQTT
  mqttClient.setServer(MQTT_BROKER, MQTT_PORT);
  mqttClient.setCallback(mqttCallback);
  
  Serial.println("\n[✅] Setup complete!\n");
}

// ======================== MAIN LOOP ========================

void loop() {
  // Check the pump first: reconnecting below can block for many seconds
  if (pumpActive && (millis() - irrigationStartTime >= irrigationDuration)) {
    stopIrrigation();
  }
  
  // Maintain MQTT connection
  if (!mqttClient.connected()) {
    reconnectMQTT();
  }
  mqttClient.loop();
  
  // Read and publish sensors periodically
  unsigned long now = millis();
  if (now - lastSensorRead >= SENSOR_INTERVAL) {
    lastSensorRead = now;
    readAndPublishSensors();
  }
  
  // Auto-stop irrigation if duration exceeded
  if (pumpActive && (now - irrigationStartTime >= irrigationDuration)) {
    stopIrrigation();
  }
}

// ======================== WiFi FUNCTIONS ========================

void connectWiFi() {
  Serial.print("\n[🔄] Connecting to WiFi: ");
  Serial.println(WIFI_SSID);
  
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  
  int attempts = 0;
  while (WiFi.status() != WL_CONNECTED && attempts < 20) {
    delay(500);
    Serial.print(".");
    attempts++;
  }
  
  if (WiFi.status() == WL_CONNECTED) {
    Serial.println("\n[✓] WiFi connected!");
    Serial.print("IP Address: ");
    Serial.println(WiFi.localIP());
  } else {
    Serial.println("\n[❌] WiFi connection failed!");
  }
}

// ======================== MQTT FUNCTIONS ========================

void reconnectMQTT() {
  // WiFi and MQTT reconnects block loop(), so its pump timer cannot run.
  // Switch the pump off first rather than risk overwatering.
  stopIrrigation();
  
  if (WiFi.status() != WL_CONNECTED) {
    connectWiFi();
    return;
  }
  
  Serial.print("[🔄] Connecting to MQTT broker...");
  
  if (mqttClient.connect(MQTT_CLIENT_ID)) {
    Serial.println(" connected!");
    mqttClient.subscribe(MQTT_TOPIC_COMMAND);
    Serial.print("[✓] Subscribed to: ");
    Serial.println(MQTT_TOPIC_COMMAND);
  } else {
    Serial.print(" failed, rc=");
    Serial.println(mqttClient.state());
    delay(5000);
  }
}

void mqttCallback(char* topic, byte* payload, unsigned int length) {
  Serial.println("\n[📥] Command received");
  
  // Parse JSON
  StaticJsonDocument<256> doc;
  DeserializationError error = deserializeJson(doc, payload, length);
  
  if (error) {
    Serial.print("[❌] JSON parsing failed: ");
    Serial.println(error.c_str());
    return;
  }
  
  const char* deviceId = doc["device_id"];
  const char* action = doc["action"];
  
  // A message without these fields would crash strcmp
  if (deviceId == nullptr || action == nullptr) {
    Serial.println("[❌] Command ignored: device_id or action missing");
    return;
  }
  
  // Check if command is for this device
  if (strcmp(deviceId, DEVICE_ID) != 0) {
    return;
  }
  
  Serial.print("Action: ");
  Serial.println(action);
  
  // Execute command
  if (strcmp(action, "irrigate") == 0) {
    int duration = doc["parameters"]["duration"] | 5;  // Default 5 seconds
    startIrrigation(duration);
  } else if (strcmp(action, "stop") == 0) {
    stopIrrigation();
  } else if (strcmp(action, "set_threshold") == 0) {
    minMoisture = doc["parameters"]["min_moisture"] | minMoisture;
    maxMoisture = doc["parameters"]["max_moisture"] | maxMoisture;
    autoIrrigate = doc["parameters"]["auto_irrigate"] | autoIrrigate;
    Serial.println("[⚙️] Thresholds updated");
  }
}

// ======================== SENSOR FUNCTIONS ========================

void readAndPublishSensors() {
  // Read sensors
  float moisture = readSoilMoisture();
  float temperature = dht.readTemperature();
  float humidity = dht.readHumidity();
  float light = lightMeter.readLightLevel();
  
  // Validate readings
  if (isnan(temperature) || isnan(humidity)) {
    // Sent as null below: a fake 0 would look like a real reading
    Serial.println("[❌] DHT22 reading failed");
  }
  
  // Create JSON payload
  StaticJsonDocument<256> doc;
  doc["device_id"] = DEVICE_ID;
  doc["timestamp"] = millis();
  doc["soil_moisture"] = moisture;
  if (isnan(temperature)) doc["temperature"] = nullptr; else doc["temperature"] = temperature;
  if (isnan(humidity)) doc["humidity"] = nullptr; else doc["humidity"] = humidity;
  doc["light"] = light;
  doc["pump_status"] = pumpActive;
  
  char buffer[256];
  serializeJson(doc, buffer);
  
  // Publish to MQTT
  if (mqttClient.publish(MQTT_TOPIC_TELEMETRY, buffer)) {
    Serial.println("\n[📤] Telemetry published:");
    Serial.print("  💧 Moisture: ");
    Serial.print(moisture, 1);
    Serial.println("%");
    Serial.print("  🌡️  Temp: ");
    Serial.print(temperature, 1);
    Serial.println("°C");
    Serial.print("  💨 Humidity: ");
    Serial.print(humidity, 1);
    Serial.println("%");
    Serial.print("  ☀️  Light: ");
    Serial.print(light, 0);
    Serial.println(" lux");
  } else {
    Serial.println("[❌] Failed to publish telemetry");
  }
  
  // Auto-irrigation check
  if (autoIrrigate && moisture < minMoisture) {
    if ((millis() - lastIrrigation) >= MIN_IRRIGATION_INTERVAL) {
      Serial.println("[⚠️] Low moisture detected - auto-irrigation triggered");
      startIrrigation(5);  // 5 second irrigation
    }
  }
}

float readSoilMoisture() {
  // Read analog value (0-4095 for ESP32 12-bit ADC)
  int rawValue = analogRead(SOIL_MOISTURE_PIN);
  
  // Convert to percentage (calibrate these values for your sensor)
  // Typical capacitive sensor: dry ~2800, wet ~1200
  float moisture = map(rawValue, 2800, 1200, 0, 100);
  moisture = constrain(moisture, 0, 100);
  
  return moisture;
}

// ======================== IRRIGATION FUNCTIONS ========================

void startIrrigation(int duration) {
  // Safety check
  if (lastIrrigation != 0 && (millis() - lastIrrigation) < MIN_IRRIGATION_INTERVAL) {
    Serial.println("[⚠️] Irrigation rejected: Too soon after last watering");
    return;
  }
  
  // Limit duration. A negative value used to become a huge unsigned number,
  // which kept the pump running.
  if (duration < 1) {
    Serial.println("[⚠️] Irrigation rejected: duration must be at least 1 second");
    return;
  }
  if (duration > (MAX_IRRIGATION_DURATION / 1000)) {
    duration = MAX_IRRIGATION_DURATION / 1000;
  }
  
  pumpActive = true;
  irrigationStartTime = millis();
  irrigationDuration = duration * 1000UL;
  lastIrrigation = millis();
  
  digitalWrite(RELAY_PIN, HIGH);
  
  Serial.print("[💧] Water pump STARTED for ");
  Serial.print(duration);
  Serial.println(" seconds");
}

void stopIrrigation() {
  if (!pumpActive) return;
  
  pumpActive = false;
  digitalWrite(RELAY_PIN, LOW);
  
  Serial.println("[🛑] Water pump STOPPED");
}

// ======================== UTILITY FUNCTIONS ========================

void printStatus() {
  Serial.println("\n=== System Status ===");
  Serial.print("WiFi: ");
  Serial.println(WiFi.status() == WL_CONNECTED ? "Connected" : "Disconnected");
  Serial.print("MQTT: ");
  Serial.println(mqttClient.connected() ? "Connected" : "Disconnected");
  Serial.print("Pump: ");
  Serial.println(pumpActive ? "ON" : "OFF");
  Serial.println("===================\n");
}
