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
  },

  // Failover
  getCloudStatus: async () => {
    const response = await axios.get(`${API_BASE_URL}/failover/status`);
    return response.data;
  },

  getFailoverHistory: async (skip = 0, limit = 100, hours = 24) => {
    const response = await axios.get(`${API_BASE_URL}/failover/history`, {
      params: { skip, limit, hours }
    });
    return response.data;
  },

  simulateAwsFailure: async () => {
    const response = await axios.post(`${API_BASE_URL}/failover/simulate/aws/down`);
    return response.data;
  },

  simulateAwsRecovery: async () => {
    const response = await axios.post(`${API_BASE_URL}/failover/simulate/aws/up`);
    return response.data;
  },

  simulateAzureFailure: async () => {
    const response = await axios.post(`${API_BASE_URL}/failover/simulate/azure/down`);
    return response.data;
  },

  simulateAzureRecovery: async () => {
    const response = await axios.post(`${API_BASE_URL}/failover/simulate/azure/up`);
    return response.data;
  },

  manualFailover: async (fromCloud, toCloud, reason) => {
    const response = await axios.post(`${API_BASE_URL}/failover/failover/manual`, {
      from_cloud: fromCloud,
      to_cloud: toCloud,
      reason: reason
    });
    return response.data;
  },

  startFailoverService: async () => {
    const response = await axios.post(`${API_BASE_URL}/failover/service/start`);
    return response.data;
  },

  stopFailoverService: async () => {
    const response = await axios.post(`${API_BASE_URL}/failover/service/stop`);
    return response.data;
  },

  getFailoverServiceStatus: async () => {
    const response = await axios.get(`${API_BASE_URL}/failover/status/service`);
    return response.data;
  }
};

export default monitoringService;
