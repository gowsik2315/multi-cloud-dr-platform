import axios from 'axios';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000/api/v1';

const monitoringService = {
  // Monitored Services
  getServices: async (activeOnly = false) => {
    const response = await axios.get(`${API_BASE_URL}/monitor/services`, {
      params: { active_only: activeOnly }
    });
    return response.data;
  },

  getService: async (serviceId) => {
    const response = await axios.get(`${API_BASE_URL}/monitor/services/${serviceId}`);
    return response.data;
  },

  createService: async (serviceData) => {
    const response = await axios.post(`${API_BASE_URL}/monitor/services`, serviceData);
    return response.data;
  },

  updateService: async (serviceId, serviceData) => {
    const response = await axios.put(`${API_BASE_URL}/monitor/services/${serviceId}`, serviceData);
    return response.data;
  },

  deleteService: async (serviceId) => {
    await axios.delete(`${API_BASE_URL}/monitor/services/${serviceId}`);
  },

  // Health Status
  getHealthStatus: async () => {
    const response = await axios.get(`${API_BASE_URL}/monitor/status`);
    return response.data;
  },

  getServiceHealthStatus: async (serviceName) => {
    const response = await axios.get(`${API_BASE_URL}/monitor/status/${serviceName}`);
    return response.data;
  },

  // Health History
  getHealthHistory: async (serviceName, hours = 24) => {
    const response = await axios.get(`${API_BASE_URL}/monitor/history/${serviceName}`, {
      params: { hours }
    });
    return response.data;
  },

  // Statistics
  getStatistics: async () => {
    const response = await axios.get(`${API_BASE_URL}/monitor/stats`);
    return response.data;
  },

  // Metrics (Prometheus format)
  getMetrics: async () => {
    const response = await axios.get(`${API_BASE_URL}/monitor/metrics`, {
      headers: {
        'Accept': 'text/plain'
      }
    });
    return response.data;
  },

  // Control
  startMonitoring: async () => {
    const response = await axios.post(`${API_BASE_URL}/monitor/start`);
    return response.data;
  },

  stopMonitoring: async () => {
    const response = await axios.post(`${API_BASE_URL}/monitor/stop`);
    return response.data;
  },

  getMonitoringStatus: async () => {
    const response = await axios.get(`${API_BASE_URL}/monitor/status`);
    return response.data;
  }
};

export default monitoringService;
