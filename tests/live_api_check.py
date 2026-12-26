#!/usr/bin/env python3
"""
GreenGuard IoT Backend API Test Suite
Tests all backend endpoints for functionality and error handling
"""

import requests
import json
import time
import sys
from datetime import datetime

# Configuration
import os
BACKEND_URL = os.environ.get("BACKEND_URL", "http://localhost:8001") + "/api"
TEST_DEVICE_ID = "ESP32_TEST_001"
SIMULATOR_DEVICE_ID = "ESP32_SIMULATOR_001"

class BackendTester:
    def __init__(self):
        self.session = requests.Session()
        self.test_results = []
        self.failed_tests = []
        
    def log_test(self, test_name, success, message="", response_data=None):
        """Log test result"""
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} {test_name}: {message}")
        
        self.test_results.append({
            "test": test_name,
            "success": success,
            "message": message,
            "response_data": response_data
        })
        
        if not success:
            self.failed_tests.append(test_name)
    
    def test_health_check(self):
        """Test health check endpoint"""
        try:
            response = self.session.get(f"{BACKEND_URL}/health")
            
            if response.status_code == 200:
                data = response.json()
                mqtt_connected = data.get('mqtt_connected', False)
                
                if mqtt_connected:
                    self.log_test("Health Check", True, "API healthy, MQTT connected", data)
                else:
                    self.log_test("Health Check", False, "API healthy but MQTT not connected", data)
            else:
                self.log_test("Health Check", False, f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_test("Health Check", False, f"Exception: {str(e)}")
    
    def test_device_registration(self):
        """Test device registration"""
        try:
            # First, try to register a new test device
            device_data = {
                "device_id": TEST_DEVICE_ID,
                "device_name": "Test Plant",
                "plant_type": "Mint",
                "location": "Lab"
            }
            
            response = self.session.post(f"{BACKEND_URL}/devices", json=device_data)
            
            if response.status_code == 200:
                data = response.json()
                self.log_test("Device Registration", True, f"Device {TEST_DEVICE_ID} registered successfully", data)
            elif response.status_code == 400 and "already registered" in response.text:
                self.log_test("Device Registration", True, f"Device {TEST_DEVICE_ID} already exists (expected)")
            else:
                self.log_test("Device Registration", False, f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_test("Device Registration", False, f"Exception: {str(e)}")
    
    def test_get_devices(self):
        """Test getting all devices"""
        try:
            response = self.session.get(f"{BACKEND_URL}/devices")
            
            if response.status_code == 200:
                devices = response.json()
                if isinstance(devices, list):
                    self.log_test("Get All Devices", True, f"Retrieved {len(devices)} devices")
                    return devices
                else:
                    self.log_test("Get All Devices", False, "Response is not a list")
            else:
                self.log_test("Get All Devices", False, f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_test("Get All Devices", False, f"Exception: {str(e)}")
        
        return []
    
    def test_get_device_details(self, device_id):
        """Test getting specific device details"""
        try:
            response = self.session.get(f"{BACKEND_URL}/devices/{device_id}")
            
            if response.status_code == 200:
                device = response.json()
                self.log_test(f"Get Device Details ({device_id})", True, f"Device found: {device.get('device_name', 'Unknown')}")
                return device
            elif response.status_code == 404:
                self.log_test(f"Get Device Details ({device_id})", False, "Device not found")
            else:
                self.log_test(f"Get Device Details ({device_id})", False, f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_test(f"Get Device Details ({device_id})", False, f"Exception: {str(e)}")
        
        return None
    
    def test_latest_telemetry(self, device_id):
        """Test getting latest telemetry"""
        try:
            response = self.session.get(f"{BACKEND_URL}/devices/{device_id}/latest")
            
            if response.status_code == 200:
                telemetry = response.json()
                moisture = telemetry.get('soil_moisture', 'N/A')
                temp = telemetry.get('temperature', 'N/A')
                self.log_test(f"Latest Telemetry ({device_id})", True, f"Moisture: {moisture}%, Temp: {temp}°C")
                return telemetry
            elif response.status_code == 404:
                self.log_test(f"Latest Telemetry ({device_id})", False, "No telemetry data found")
            else:
                self.log_test(f"Latest Telemetry ({device_id})", False, f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_test(f"Latest Telemetry ({device_id})", False, f"Exception: {str(e)}")
        
        return None
    
    def test_telemetry_history(self, device_id, limit=10):
        """Test getting telemetry history"""
        try:
            response = self.session.get(f"{BACKEND_URL}/devices/{device_id}/telemetry?limit={limit}")
            
            if response.status_code == 200:
                telemetry_list = response.json()
                if isinstance(telemetry_list, list):
                    self.log_test(f"Telemetry History ({device_id})", True, f"Retrieved {len(telemetry_list)} readings")
                    return telemetry_list
                else:
                    self.log_test(f"Telemetry History ({device_id})", False, "Response is not a list")
            else:
                self.log_test(f"Telemetry History ({device_id})", False, f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_test(f"Telemetry History ({device_id})", False, f"Exception: {str(e)}")
        
        return []
    
    def test_send_command(self, device_id):
        """Test sending command to device"""
        try:
            command_data = {
                "device_id": device_id,
                "action": "irrigate",
                "parameters": {"duration": 3}
            }
            
            response = self.session.post(f"{BACKEND_URL}/devices/{device_id}/command", json=command_data)
            
            if response.status_code == 200:
                result = response.json()
                self.log_test(f"Send Command ({device_id})", True, f"Command sent: {command_data['action']}")
                return result
            elif response.status_code == 503:
                self.log_test(f"Send Command ({device_id})", False, "MQTT broker not connected")
            else:
                self.log_test(f"Send Command ({device_id})", False, f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_test(f"Send Command ({device_id})", False, f"Exception: {str(e)}")
        
        return None
    
    def test_get_thresholds(self, device_id):
        """Test getting device thresholds"""
        try:
            response = self.session.get(f"{BACKEND_URL}/devices/{device_id}/thresholds")
            
            if response.status_code == 200:
                thresholds = response.json()
                min_moisture = thresholds.get('min_moisture', 'N/A')
                auto_irrigate = thresholds.get('auto_irrigate', 'N/A')
                self.log_test(f"Get Thresholds ({device_id})", True, f"Min moisture: {min_moisture}%, Auto-irrigate: {auto_irrigate}")
                return thresholds
            else:
                self.log_test(f"Get Thresholds ({device_id})", False, f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_test(f"Get Thresholds ({device_id})", False, f"Exception: {str(e)}")
        
        return None
    
    def test_update_thresholds(self, device_id):
        """Test updating device thresholds"""
        try:
            threshold_data = {
                "device_id": device_id,
                "min_moisture": 35,
                "auto_irrigate": True
            }
            
            response = self.session.put(f"{BACKEND_URL}/devices/{device_id}/thresholds", json=threshold_data)
            
            if response.status_code == 200:
                result = response.json()
                self.log_test(f"Update Thresholds ({device_id})", True, "Thresholds updated successfully")
                return result
            else:
                self.log_test(f"Update Thresholds ({device_id})", False, f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_test(f"Update Thresholds ({device_id})", False, f"Exception: {str(e)}")
        
        return None
    
    def test_get_alerts(self, device_id):
        """Test getting device alerts"""
        try:
            response = self.session.get(f"{BACKEND_URL}/devices/{device_id}/alerts")
            
            if response.status_code == 200:
                alerts = response.json()
                if isinstance(alerts, list):
                    active_alerts = [a for a in alerts if not a.get('resolved', True)]
                    self.log_test(f"Get Alerts ({device_id})", True, f"Retrieved {len(alerts)} alerts ({len(active_alerts)} active)")
                    return alerts
                else:
                    self.log_test(f"Get Alerts ({device_id})", False, "Response is not a list")
            else:
                self.log_test(f"Get Alerts ({device_id})", False, f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_test(f"Get Alerts ({device_id})", False, f"Exception: {str(e)}")
        
        return []
    
    def test_statistics(self):
        """Test getting system statistics"""
        try:
            response = self.session.get(f"{BACKEND_URL}/statistics")
            
            if response.status_code == 200:
                stats = response.json()
                total_devices = stats.get('total_devices', 0)
                online_devices = stats.get('online_devices', 0)
                active_alerts = stats.get('active_alerts', 0)
                self.log_test("Statistics", True, f"Devices: {total_devices} ({online_devices} online), Alerts: {active_alerts}")
                return stats
            else:
                self.log_test("Statistics", False, f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_test("Statistics", False, f"Exception: {str(e)}")
        
        return None
    
    def test_ai_analysis(self, device_id):
        """Test AI analysis endpoint"""
        try:
            analysis_data = {
                "device_id": device_id,
                "days": 7
            }
            
            response = self.session.post(f"{BACKEND_URL}/devices/{device_id}/ai-analysis", json=analysis_data)
            
            if response.status_code == 200:
                analysis = response.json()
                self.log_test(f"AI Analysis ({device_id})", True, "AI analysis completed successfully")
                return analysis
            elif response.status_code == 404:
                self.log_test(f"AI Analysis ({device_id})", False, "No telemetry data found for analysis")
            elif response.status_code == 500:
                self.log_test(f"AI Analysis ({device_id})", False, "AI analysis failed (likely API key or LLM issue)")
            else:
                self.log_test(f"AI Analysis ({device_id})", False, f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_test(f"AI Analysis ({device_id})", False, f"Exception: {str(e)}")
        
        return None
    
    def run_comprehensive_test(self):
        """Run all backend tests"""
        print("=" * 60)
        print("🧪 GreenGuard IoT Backend API Test Suite")
        print("=" * 60)
        print(f"Backend URL: {BACKEND_URL}")
        print(f"Test Device ID: {TEST_DEVICE_ID}")
        print(f"Simulator Device ID: {SIMULATOR_DEVICE_ID}")
        print("=" * 60)
        
        # 1. Health Check
        print("\n1️⃣ Testing Health Check...")
        self.test_health_check()
        
        # 2. Device Management
        print("\n2️⃣ Testing Device Management...")
        self.test_device_registration()
        devices = self.test_get_devices()
        self.test_get_device_details(TEST_DEVICE_ID)
        
        # Check if simulator device exists
        simulator_exists = any(d.get('device_id') == SIMULATOR_DEVICE_ID for d in devices)
        if simulator_exists:
            self.test_get_device_details(SIMULATOR_DEVICE_ID)
        else:
            print(f"⚠️  Simulator device {SIMULATOR_DEVICE_ID} not found in device list")
        
        # 3. Telemetry (wait for simulator data)
        print("\n3️⃣ Testing Telemetry...")
        if simulator_exists:
            print("⏳ Waiting 20 seconds for simulator to publish data...")
            time.sleep(20)
            
            self.test_latest_telemetry(SIMULATOR_DEVICE_ID)
            self.test_telemetry_history(SIMULATOR_DEVICE_ID, 10)
        else:
            print("⚠️  Skipping telemetry tests - simulator device not found")
        
        # 4. Commands
        print("\n4️⃣ Testing Commands...")
        if simulator_exists:
            self.test_send_command(SIMULATOR_DEVICE_ID)
            print("⏳ Waiting 5 seconds to check command reception...")
            time.sleep(5)
        else:
            print("⚠️  Skipping command tests - simulator device not found")
        
        # 5. Thresholds
        print("\n5️⃣ Testing Thresholds...")
        if simulator_exists:
            self.test_get_thresholds(SIMULATOR_DEVICE_ID)
            self.test_update_thresholds(SIMULATOR_DEVICE_ID)
        else:
            print("⚠️  Skipping threshold tests - simulator device not found")
        
        # 6. Alerts
        print("\n6️⃣ Testing Alerts...")
        if simulator_exists:
            self.test_get_alerts(SIMULATOR_DEVICE_ID)
        else:
            print("⚠️  Skipping alert tests - simulator device not found")
        
        # 7. Statistics
        print("\n7️⃣ Testing Statistics...")
        self.test_statistics()
        
        # 8. AI Analysis
        print("\n8️⃣ Testing AI Analysis...")
        if simulator_exists:
            self.test_ai_analysis(SIMULATOR_DEVICE_ID)
        else:
            print("⚠️  Skipping AI analysis tests - simulator device not found")
        
        # Summary
        self.print_summary()
    
    def print_summary(self):
        """Print test summary"""
        print("\n" + "=" * 60)
        print("📊 TEST SUMMARY")
        print("=" * 60)
        
        total_tests = len(self.test_results)
        passed_tests = len([t for t in self.test_results if t['success']])
        failed_tests = total_tests - passed_tests
        
        print(f"Total Tests: {total_tests}")
        print(f"✅ Passed: {passed_tests}")
        print(f"❌ Failed: {failed_tests}")
        print(f"Success Rate: {(passed_tests/total_tests)*100:.1f}%")
        
        if self.failed_tests:
            print(f"\n🚨 FAILED TESTS:")
            for test in self.failed_tests:
                print(f"   • {test}")
        
        print("\n" + "=" * 60)

if __name__ == "__main__":
    tester = BackendTester()
    tester.run_comprehensive_test()