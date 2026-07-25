import React, { useState, useEffect } from 'react';
import monitoringService from '../services/monitoringService';

const MonitoringDashboard = () => {
  const [services, setServices] = useState([]);
  const [healthStatus, setHealthStatus] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const fetchData = async () => {
    try {
      setLoading(true);
      setError(null);
      
      const [servicesData, statusData] = await Promise.all([
        monitoringService.getServices(true),
        monitoringService.getHealthStatus()
      ]);
      
      setServices(servicesData);
      setHealthStatus(statusData);
    } catch (err) {
      setError(err.message || 'Failed to fetch data');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 30000);
    return () => clearInterval(interval);
  }, []);

  if (loading) return <div>Loading...</div>;
  if (error) return <div>Error: {error}</div>;

  return (
    <div>
      <h1>Health Monitoring Dashboard</h1>
      <div>
        <h2>Services ({services.length})</h2>
        <table>
          <thead>
            <tr>
              <th>Service</th>
              <th>Status</th>
              <th>Last Checked</th>
              <th>Response Time</th>
            </tr>
          </thead>
          <tbody>
            {services.map(service => {
              const status = healthStatus.find(s => s.service_name === service.name);
              const isHealthy = status ? status.is_healthy : null;
              return (
                <tr key={service.id}>
                  <td>{service.name}</td>
                  <td className={isHealthy ? 'healthy' : 'unhealthy'}>
                    {isHealthy ? 'Healthy' : 'Unhealthy'}
                  </td>
                  <td>{status ? new Date(status.last_check_time).toLocaleTimeString() : 'Never'}</td>
                  <td>{status && status.last_response_time_ms !== null ? `${status.last_response_time_ms}ms` : 'N/A'}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
};

export default MonitoringDashboard;
