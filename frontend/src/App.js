import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, AreaChart, Area } from 'recharts';
import './App.css';

const API_URL = process.env.REACT_APP_BACKEND_URL || 'http://localhost:8001';

function App() {
  const [devices, setDevices] = useState([]);
  const [selectedDevice, setSelectedDevice] = useState(null);
  const [telemetry, setTelemetry] = useState([]);
  const [latestData, setLatestData] = useState(null);
  const [alerts, setAlerts] = useState([]);
  const [thresholds, setThresholds] = useState(null);
  const [statistics, setStatistics] = useState({});
  const [aiAnalysis, setAiAnalysis] = useState(null);
  const [loading, setLoading] = useState(false);
  const [activeTab, setActiveTab] = useState('dashboard');
  const [showAddDevice, setShowAddDevice] = useState(false);
  const [newDevice, setNewDevice] = useState({
    device_id: '',
    device_name: '',
    plant_type: 'Basil',
    location: 'Indoor'
  });

  const plantTypes = ['Basil', 'Tomato', 'Mint', 'Rosemary', 'Lavender', 'Succulent', 'Fern', 'Orchid', 'Other'];

  useEffect(() => {
    fetchDevices();
    fetchStatistics();
    const interval = setInterval(() => {
      if (selectedDevice) {
        fetchLatestTelemetry(selectedDevice.device_id);
        fetchAlerts(selectedDevice.device_id);
      }
    }, 5000);
    return () => clearInterval(interval);
  }, [selectedDevice]);

  const fetchDevices = async () => {
    try {
      const response = await axios.get(`${API_URL}/api/devices`);
      setDevices(response.data);
      if (response.data.length > 0 && !selectedDevice) {
        setSelectedDevice(response.data[0]);
      }
    } catch (error) {
      console.error('Error fetching devices:', error);
    }
  };

  const fetchStatistics = async () => {
    try {
      const response = await axios.get(`${API_URL}/api/statistics`);
      setStatistics(response.data);
    } catch (error) {
      console.error('Error fetching statistics:', error);
    }
  };

  const fetchLatestTelemetry = async (deviceId) => {
    try {
      const response = await axios.get(`${API_URL}/api/devices/${deviceId}/latest`);
      setLatestData(response.data);
    } catch (error) {
      console.error('Error fetching latest telemetry:', error);
    }
  };

  const fetchTelemetryHistory = async (deviceId) => {
    try {
      const response = await axios.get(`${API_URL}/api/devices/${deviceId}/telemetry?limit=50`);
      const formattedData = response.data.reverse().map(item => ({
        time: new Date(item.timestamp).toLocaleTimeString(),
        moisture: item.soil_moisture,
        temperature: item.temperature,
        humidity: item.humidity,
        light: item.light / 1000 // Convert to K lux for better visualization
      }));
      setTelemetry(formattedData);
    } catch (error) {
      console.error('Error fetching telemetry history:', error);
    }
  };

  const fetchAlerts = async (deviceId) => {
    try {
      const response = await axios.get(`${API_URL}/api/devices/${deviceId}/alerts?resolved=false`);
      setAlerts(response.data);
    } catch (error) {
      console.error('Error fetching alerts:', error);
    }
  };

  const fetchThresholds = async (deviceId) => {
    try {
      const response = await axios.get(`${API_URL}/api/devices/${deviceId}/thresholds`);
      setThresholds(response.data);
    } catch (error) {
      console.error('Error fetching thresholds:', error);
    }
  };

  const handleDeviceSelect = async (device) => {
    setSelectedDevice(device);
    await fetchLatestTelemetry(device.device_id);
    await fetchTelemetryHistory(device.device_id);
    await fetchAlerts(device.device_id);
    await fetchThresholds(device.device_id);
  };

  const sendCommand = async (action, parameters = {}) => {
    try {
      await axios.post(`${API_URL}/api/devices/${selectedDevice.device_id}/command`, {
        device_id: selectedDevice.device_id,
        action,
        parameters
      });
      alert(`Command '${action}' sent successfully!`);
    } catch (error) {
      alert('Failed to send command');
    }
  };

  const updateThresholds = async () => {
    try {
      await axios.put(`${API_URL}/api/devices/${selectedDevice.device_id}/thresholds`, thresholds);
      alert('Thresholds updated successfully!');
    } catch (error) {
      alert('Failed to update thresholds');
    }
  };

  const getAIAnalysis = async () => {
    setLoading(true);
    try {
      const response = await axios.post(`${API_URL}/api/devices/${selectedDevice.device_id}/ai-analysis`, {
        device_id: selectedDevice.device_id,
        days: 7
      });
      setAiAnalysis(response.data);
    } catch (error) {
      alert('Failed to get AI analysis');
    }
    setLoading(false);
  };

  const resolveAlert = async (alertId) => {
    try {
      await axios.put(`${API_URL}/api/alerts/${alertId}/resolve`);
      fetchAlerts(selectedDevice.device_id);
    } catch (error) {
      alert('Failed to resolve alert');
    }
  };

  const addDevice = async () => {
    if (!newDevice.device_id || !newDevice.device_name) {
      alert('Please fill in device ID and name');
      return;
    }
    try {
      await axios.post(`${API_URL}/api/devices`, newDevice);
      setShowAddDevice(false);
      setNewDevice({ device_id: '', device_name: '', plant_type: 'Basil', location: 'Indoor' });
      fetchDevices();
      alert('Device registered successfully!');
    } catch (error) {
      alert('Failed to register device: ' + (error.response?.data?.detail || 'Unknown error'));
    }
  };

  const getStatusColor = (status) => {
    return status === 'online' ? 'text-green-400' : 'text-gray-400';
  };

  const getMoistureColor = (moisture) => {
    if (moisture < 30) return 'text-red-400';
    if (moisture > 70) return 'text-blue-400';
    return 'text-green-400';
  };

  const getTempColor = (temp) => {
    if (temp < 15) return 'text-blue-400';
    if (temp > 30) return 'text-red-400';
    return 'text-green-400';
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-green-900 via-emerald-800 to-teal-900">
      {/* Header */}
      <header className="bg-black bg-opacity-30 backdrop-blur-lg border-b border-green-500 border-opacity-30">
        <div className="container mx-auto px-6 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <div className="w-12 h-12 bg-gradient-to-br from-green-400 to-emerald-500 rounded-xl flex items-center justify-center shadow-lg">
                <span className="text-2xl">🌱</span>
              </div>
              <div>
                <h1 className="text-3xl font-bold text-white">GreenGuard</h1>
                <p className="text-green-300 text-sm">IoT Smart Plant Care System</p>
              </div>
            </div>
            <div className="flex space-x-6">
              <div className="text-center">
                <p className="text-2xl font-bold text-white">{statistics.total_devices || 0}</p>
                <p className="text-xs text-green-300">Total Devices</p>
              </div>
              <div className="text-center">
                <p className="text-2xl font-bold text-green-400">{statistics.online_devices || 0}</p>
                <p className="text-xs text-green-300">Online</p>
              </div>
              <div className="text-center">
                <p className="text-2xl font-bold text-yellow-400">{statistics.active_alerts || 0}</p>
                <p className="text-xs text-green-300">Alerts</p>
              </div>
            </div>
          </div>
        </div>
      </header>

      <div className="container mx-auto px-6 py-8">
        <div className="grid grid-cols-12 gap-6">
          {/* Sidebar - Device List */}
          <div className="col-span-12 lg:col-span-3">
            <div className="bg-black bg-opacity-40 backdrop-blur-lg rounded-2xl p-6 border border-green-500 border-opacity-30 shadow-2xl">
              <div className="flex justify-between items-center mb-4">
                <h2 className="text-xl font-bold text-white">Devices</h2>
                <button
                  onClick={() => setShowAddDevice(!showAddDevice)}
                  className="bg-gradient-to-r from-green-500 to-emerald-500 text-white px-3 py-1 rounded-lg text-sm hover:shadow-lg transition"
                >
                  + Add
                </button>
              </div>

              {showAddDevice && (
                <div className="mb-4 p-4 bg-green-900 bg-opacity-30 rounded-lg border border-green-500 border-opacity-30">
                  <input
                    type="text"
                    placeholder="Device ID (e.g., ESP32_001)"
                    value={newDevice.device_id}
                    onChange={(e) => setNewDevice({ ...newDevice, device_id: e.target.value })}
                    className="w-full bg-black bg-opacity-50 text-white px-3 py-2 rounded-lg mb-2 border border-green-500 border-opacity-30"
                  />
                  <input
                    type="text"
                    placeholder="Device Name"
                    value={newDevice.device_name}
                    onChange={(e) => setNewDevice({ ...newDevice, device_name: e.target.value })}
                    className="w-full bg-black bg-opacity-50 text-white px-3 py-2 rounded-lg mb-2 border border-green-500 border-opacity-30"
                  />
                  <select
                    value={newDevice.plant_type}
                    onChange={(e) => setNewDevice({ ...newDevice, plant_type: e.target.value })}
                    className="w-full bg-black bg-opacity-50 text-white px-3 py-2 rounded-lg mb-2 border border-green-500 border-opacity-30"
                  >
                    {plantTypes.map(type => <option key={type} value={type}>{type}</option>)}
                  </select>
                  <input
                    type="text"
                    placeholder="Location"
                    value={newDevice.location}
                    onChange={(e) => setNewDevice({ ...newDevice, location: e.target.value })}
                    className="w-full bg-black bg-opacity-50 text-white px-3 py-2 rounded-lg mb-3 border border-green-500 border-opacity-30"
                  />
                  <button
                    onClick={addDevice}
                    className="w-full bg-green-600 text-white py-2 rounded-lg hover:bg-green-500 transition"
                  >
                    Register Device
                  </button>
                </div>
              )}

              <div className="space-y-2">
                {devices.map((device) => (
                  <div
                    key={device.device_id}
                    onClick={() => handleDeviceSelect(device)}
                    className={`p-4 rounded-xl cursor-pointer transition ${
                      selectedDevice?.device_id === device.device_id
                        ? 'bg-gradient-to-r from-green-600 to-emerald-600 shadow-lg'
                        : 'bg-green-900 bg-opacity-30 hover:bg-opacity-50'
                    }`}
                  >
                    <div className="flex justify-between items-start">
                      <div>
                        <p className="font-semibold text-white">{device.device_name}</p>
                        <p className="text-xs text-green-300">{device.plant_type}</p>
                        <p className="text-xs text-green-400 mt-1">{device.location}</p>
                      </div>
                      <span className={`text-xl ${getStatusColor(device.status)}`}>●</span>
                    </div>
                  </div>
                ))}
              </div>

              {devices.length === 0 && (
                <p className="text-green-300 text-center py-8">No devices registered</p>
              )}
            </div>
          </div>

          {/* Main Content */}
          <div className="col-span-12 lg:col-span-9">
            {selectedDevice ? (
              <>
                {/* Tabs */}
                <div className="flex space-x-2 mb-6">
                  {['dashboard', 'analytics', 'controls', 'ai-insights'].map((tab) => (
                    <button
                      key={tab}
                      onClick={() => setActiveTab(tab)}
                      className={`px-6 py-3 rounded-xl font-semibold transition ${
                        activeTab === tab
                          ? 'bg-gradient-to-r from-green-500 to-emerald-500 text-white shadow-lg'
                          : 'bg-black bg-opacity-40 text-green-300 hover:bg-opacity-60'
                      }`}
                    >
                      {tab.charAt(0).toUpperCase() + tab.slice(1).replace('-', ' ')}
                    </button>
                  ))}
                </div>

                {/* Dashboard Tab */}
                {activeTab === 'dashboard' && latestData && (
                  <div className="space-y-6">
                    {/* Latest Readings */}
                    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                      <div className="bg-gradient-to-br from-blue-600 to-blue-800 rounded-2xl p-6 shadow-2xl">
                        <div className="flex items-center justify-between">
                          <div>
                            <p className="text-blue-200 text-sm">Soil Moisture</p>
                            <p className={`text-4xl font-bold ${getMoistureColor(latestData.soil_moisture)}`}>
                              {latestData.soil_moisture.toFixed(1)}%
                            </p>
                          </div>
                          <span className="text-5xl">💧</span>
                        </div>
                      </div>

                      <div className="bg-gradient-to-br from-red-600 to-orange-600 rounded-2xl p-6 shadow-2xl">
                        <div className="flex items-center justify-between">
                          <div>
                            <p className="text-red-200 text-sm">Temperature</p>
                            <p className={`text-4xl font-bold ${getTempColor(latestData.temperature)}`}>
                              {latestData.temperature == null ? 'No reading' : `${latestData.temperature.toFixed(1)}°C`}
                            </p>
                          </div>
                          <span className="text-5xl">🌡️</span>
                        </div>
                      </div>

                      <div className="bg-gradient-to-br from-teal-600 to-cyan-600 rounded-2xl p-6 shadow-2xl">
                        <div className="flex items-center justify-between">
                          <div>
                            <p className="text-teal-200 text-sm">Humidity</p>
                            <p className="text-4xl font-bold text-white">
                              {latestData.humidity == null ? 'No reading' : `${latestData.humidity.toFixed(1)}%`}
                            </p>
                          </div>
                          <span className="text-5xl">💨</span>
                        </div>
                      </div>

                      <div className="bg-gradient-to-br from-yellow-500 to-orange-500 rounded-2xl p-6 shadow-2xl">
                        <div className="flex items-center justify-between">
                          <div>
                            <p className="text-yellow-200 text-sm">Light</p>
                            <p className="text-4xl font-bold text-white">
                              {(latestData.light / 1000).toFixed(1)}K
                            </p>
                            <p className="text-yellow-200 text-xs">lux</p>
                          </div>
                          <span className="text-5xl">☀️</span>
                        </div>
                      </div>
                    </div>

                    {/* Alerts */}
                    {alerts.length > 0 && (
                      <div className="bg-black bg-opacity-40 backdrop-blur-lg rounded-2xl p-6 border border-yellow-500 border-opacity-30 shadow-2xl">
                        <h3 className="text-xl font-bold text-white mb-4">🔔 Active Alerts</h3>
                        <div className="space-y-2">
                          {alerts.map((alert) => (
                            <div
                              key={alert.id}
                              className="flex justify-between items-center bg-yellow-900 bg-opacity-30 p-4 rounded-xl border border-yellow-500 border-opacity-30"
                            >
                              <div>
                                <p className="text-white font-semibold">{alert.message}</p>
                                <p className="text-yellow-300 text-xs">
                                  {new Date(alert.timestamp).toLocaleString()}
                                </p>
                              </div>
                              <button
                                onClick={() => resolveAlert(alert.id)}
                                className="bg-green-600 text-white px-4 py-2 rounded-lg hover:bg-green-500 transition text-sm"
                              >
                                Resolve
                              </button>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}

                    {/* Quick Actions */}
                    <div className="bg-black bg-opacity-40 backdrop-blur-lg rounded-2xl p-6 border border-green-500 border-opacity-30 shadow-2xl">
                      <h3 className="text-xl font-bold text-white mb-4">🎮 Quick Actions</h3>
                      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                        <button
                          onClick={() => sendCommand('irrigate', { duration: 5 })}
                          className="bg-gradient-to-r from-blue-600 to-cyan-600 text-white py-4 rounded-xl hover:shadow-lg transition font-semibold"
                        >
                          💧 Water Now
                        </button>
                        <button
                          onClick={() => sendCommand('stop')}
                          className="bg-gradient-to-r from-red-600 to-pink-600 text-white py-4 rounded-xl hover:shadow-lg transition font-semibold"
                        >
                          🛑 Stop Pump
                        </button>
                        <button
                          onClick={() => fetchTelemetryHistory(selectedDevice.device_id)}
                          className="bg-gradient-to-r from-purple-600 to-indigo-600 text-white py-4 rounded-xl hover:shadow-lg transition font-semibold"
                        >
                          📊 Refresh
                        </button>
                        <button
                          onClick={getAIAnalysis}
                          className="bg-gradient-to-r from-green-600 to-emerald-600 text-white py-4 rounded-xl hover:shadow-lg transition font-semibold"
                        >
                          🤖 AI Analysis
                        </button>
                      </div>
                    </div>
                  </div>
                )}

                {/* Analytics Tab */}
                {activeTab === 'analytics' && (
                  <div className="space-y-6">
                    <div className="bg-black bg-opacity-40 backdrop-blur-lg rounded-2xl p-6 border border-green-500 border-opacity-30 shadow-2xl">
                      <h3 className="text-xl font-bold text-white mb-4">📈 Sensor Trends</h3>
                      {telemetry.length > 0 ? (
                        <ResponsiveContainer width="100%" height={300}>
                          <AreaChart data={telemetry}>
                            <CartesianGrid strokeDasharray="3 3" stroke="#10b981" opacity={0.1} />
                            <XAxis dataKey="time" stroke="#6ee7b7" />
                            <YAxis stroke="#6ee7b7" />
                            <Tooltip
                              contentStyle={{
                                backgroundColor: '#064e3b',
                                border: '1px solid #10b981',
                                borderRadius: '8px'
                              }}
                            />
                            <Legend />
                            <Area type="monotone" dataKey="moisture" stroke="#3b82f6" fill="#3b82f6" fillOpacity={0.6} />
                            <Area type="monotone" dataKey="temperature" stroke="#ef4444" fill="#ef4444" fillOpacity={0.6} />
                            <Area type="monotone" dataKey="humidity" stroke="#06b6d4" fill="#06b6d4" fillOpacity={0.6} />
                          </AreaChart>
                        </ResponsiveContainer>
                      ) : (
                        <button
                          onClick={() => fetchTelemetryHistory(selectedDevice.device_id)}
                          className="w-full bg-green-600 text-white py-4 rounded-xl hover:bg-green-500 transition"
                        >
                          Load Analytics Data
                        </button>
                      )}
                    </div>

                    <div className="bg-black bg-opacity-40 backdrop-blur-lg rounded-2xl p-6 border border-green-500 border-opacity-30 shadow-2xl">
                      <h3 className="text-xl font-bold text-white mb-4">☀️ Light Levels</h3>
                      {telemetry.length > 0 ? (
                        <ResponsiveContainer width="100%" height={200}>
                          <LineChart data={telemetry}>
                            <CartesianGrid strokeDasharray="3 3" stroke="#10b981" opacity={0.1} />
                            <XAxis dataKey="time" stroke="#6ee7b7" />
                            <YAxis stroke="#6ee7b7" />
                            <Tooltip
                              contentStyle={{
                                backgroundColor: '#064e3b',
                                border: '1px solid #10b981',
                                borderRadius: '8px'
                              }}
                            />
                            <Legend />
                            <Line type="monotone" dataKey="light" stroke="#fbbf24" strokeWidth={3} />
                          </LineChart>
                        </ResponsiveContainer>
                      ) : (
                        <p className="text-green-300 text-center py-8">No data available</p>
                      )}
                    </div>
                  </div>
                )}

                {/* Controls Tab */}
                {activeTab === 'controls' && thresholds && (
                  <div className="bg-black bg-opacity-40 backdrop-blur-lg rounded-2xl p-6 border border-green-500 border-opacity-30 shadow-2xl">
                    <h3 className="text-xl font-bold text-white mb-6">⚙️ Threshold Configuration</h3>
                    <div className="space-y-6">
                      <div>
                        <label className="text-green-300 font-semibold">Minimum Moisture (%)</label>
                        <input
                          type="number"
                          value={thresholds.min_moisture}
                          onChange={(e) => setThresholds({ ...thresholds, min_moisture: parseFloat(e.target.value) })}
                          className="w-full bg-black bg-opacity-50 text-white px-4 py-3 rounded-lg mt-2 border border-green-500 border-opacity-30"
                        />
                      </div>
                      <div>
                        <label className="text-green-300 font-semibold">Maximum Moisture (%)</label>
                        <input
                          type="number"
                          value={thresholds.max_moisture}
                          onChange={(e) => setThresholds({ ...thresholds, max_moisture: parseFloat(e.target.value) })}
                          className="w-full bg-black bg-opacity-50 text-white px-4 py-3 rounded-lg mt-2 border border-green-500 border-opacity-30"
                        />
                      </div>
                      <div>
                        <label className="text-green-300 font-semibold">Minimum Temperature (°C)</label>
                        <input
                          type="number"
                          value={thresholds.min_temp}
                          onChange={(e) => setThresholds({ ...thresholds, min_temp: parseFloat(e.target.value) })}
                          className="w-full bg-black bg-opacity-50 text-white px-4 py-3 rounded-lg mt-2 border border-green-500 border-opacity-30"
                        />
                      </div>
                      <div>
                        <label className="text-green-300 font-semibold">Maximum Temperature (°C)</label>
                        <input
                          type="number"
                          value={thresholds.max_temp}
                          onChange={(e) => setThresholds({ ...thresholds, max_temp: parseFloat(e.target.value) })}
                          className="w-full bg-black bg-opacity-50 text-white px-4 py-3 rounded-lg mt-2 border border-green-500 border-opacity-30"
                        />
                      </div>
                      <div>
                        <label className="text-green-300 font-semibold">Minimum Light (lux)</label>
                        <input
                          type="number"
                          value={thresholds.min_light}
                          onChange={(e) => setThresholds({ ...thresholds, min_light: parseFloat(e.target.value) })}
                          className="w-full bg-black bg-opacity-50 text-white px-4 py-3 rounded-lg mt-2 border border-green-500 border-opacity-30"
                        />
                      </div>
                      <div className="flex items-center space-x-3">
                        <input
                          type="checkbox"
                          checked={thresholds.auto_irrigate}
                          onChange={(e) => setThresholds({ ...thresholds, auto_irrigate: e.target.checked })}
                          className="w-5 h-5"
                        />
                        <label className="text-green-300 font-semibold">Enable Auto-Irrigation</label>
                      </div>
                      <button
                        onClick={updateThresholds}
                        className="w-full bg-gradient-to-r from-green-600 to-emerald-600 text-white py-4 rounded-xl hover:shadow-lg transition font-semibold text-lg"
                      >
                        Save Configuration
                      </button>
                    </div>
                  </div>
                )}

                {/* AI Insights Tab */}
                {activeTab === 'ai-insights' && (
                  <div className="space-y-6">
                    <div className="bg-black bg-opacity-40 backdrop-blur-lg rounded-2xl p-6 border border-green-500 border-opacity-30 shadow-2xl">
                      <h3 className="text-xl font-bold text-white mb-4">🤖 AI-Powered Plant Health Analysis</h3>
                      {!aiAnalysis ? (
                        <div className="text-center py-12">
                          <p className="text-green-300 mb-6">
                            Get intelligent recommendations based on your plant's sensor data and historical trends.
                          </p>
                          <button
                            onClick={getAIAnalysis}
                            disabled={loading}
                            className="bg-gradient-to-r from-green-600 to-emerald-600 text-white px-8 py-4 rounded-xl hover:shadow-lg transition font-semibold text-lg disabled:opacity-50"
                          >
                            {loading ? '🔄 Analyzing...' : '🚀 Start AI Analysis'}
                          </button>
                        </div>
                      ) : (
                        <div>
                          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
                            <div className="bg-green-900 bg-opacity-30 p-4 rounded-xl">
                              <p className="text-green-300 text-xs">Avg Moisture</p>
                              <p className="text-white text-2xl font-bold">{aiAnalysis.statistics.avg_moisture}%</p>
                            </div>
                            <div className="bg-green-900 bg-opacity-30 p-4 rounded-xl">
                              <p className="text-green-300 text-xs">Avg Temperature</p>
                              <p className="text-white text-2xl font-bold">{aiAnalysis.statistics.avg_temperature}°C</p>
                            </div>
                            <div className="bg-green-900 bg-opacity-30 p-4 rounded-xl">
                              <p className="text-green-300 text-xs">Avg Humidity</p>
                              <p className="text-white text-2xl font-bold">{aiAnalysis.statistics.avg_humidity}%</p>
                            </div>
                            <div className="bg-green-900 bg-opacity-30 p-4 rounded-xl">
                              <p className="text-green-300 text-xs">Avg Light</p>
                              <p className="text-white text-2xl font-bold">{aiAnalysis.statistics.avg_light} lux</p>
                            </div>
                          </div>
                          <div className="bg-gradient-to-br from-green-900 to-emerald-900 bg-opacity-50 p-6 rounded-xl border border-green-500 border-opacity-30">
                            <p className="text-green-200 text-sm mb-2">Analysis Period: {aiAnalysis.analysis_period}</p>
                            <div className="text-white whitespace-pre-wrap leading-relaxed">
                              {aiAnalysis.ai_recommendations}
                            </div>
                          </div>
                          <button
                            onClick={getAIAnalysis}
                            disabled={loading}
                            className="w-full mt-4 bg-green-600 text-white py-3 rounded-xl hover:bg-green-500 transition"
                          >
                            🔄 Refresh Analysis
                          </button>
                        </div>
                      )}
                    </div>
                  </div>
                )}
              </>
            ) : (
              <div className="bg-black bg-opacity-40 backdrop-blur-lg rounded-2xl p-12 border border-green-500 border-opacity-30 shadow-2xl text-center">
                <span className="text-9xl">🌿</span>
                <p className="text-2xl text-white font-bold mt-6">No Device Selected</p>
                <p className="text-green-300 mt-2">Add a device or select from the sidebar to get started</p>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

export default App;
