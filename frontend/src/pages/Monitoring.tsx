import React, { useState, useEffect } from 'react';
import monitoringService from '../services/monitoringService';

interface MonitoringStats {
  total_services: number;
  active_services: number;
  healthy_services: number;
  unhealthy_services: number;
  unknown_services: number;
  total_checks_24h: number;
  successful_checks_24h: number;
  failed_checks_24h: number;
  average_response_time_ms: number | null;
  uptime_percentage: number;
}

const Monitoring: React.FC = () => {
  const [services, setServices] = useState([]);
  const [healthStatus, setHealthStatus] = useState([]);
  const [stats, setStats] = useState<MonitoringStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      setLoading(true);
      const [servicesData, healthData, statsData] = await Promise.all([
        monitoringService.getServices(true),
        monitoringService.getHealthStatus(),
        monitoringService.getStatistics()
      ]);
      setServices(servicesData);
      setHealthStatus(healthData);
      setStats(statsData);
    } catch (err) {
      setError('Failed to load monitoring data');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  if (loading) return <div>Loading...</div>;
  if (error) return <div>Error: {error}</div>;

  // Create a map for quick lookup of health status by service name
  const healthMap = new Map();
  healthStatus.forEach((status: any) => {
    healthMap.set(status.service_name, status);
  });

  return (
    <div className="monitoring-dashboard">
      <h1>Monitoring Dashboard</h1>
      
      {/* Controls */}
      <div style={{ marginBottom: '20px' }}>
        <button onClick={() => monitoringService.startMonitoring()}>
          Start Monitoring
        </button>
        <button onClick={() => monitoringService.stopMonitoring()}>
          Stop Monitoring
        </button>
        <button onClick={loadData}>Refresh</button>
      </div>

      {/* Statistics */}
      {stats && (
        <div className="stats-section">
          <h2>System Statistics</h2>
          <div className="stats-grid">
            <div className="stat-card">
              <h3>Total Services</h3>
              <div className="stat-value">{stats.total_services}</div>
            </div>
            <div className="stat-card">
              <h3>Active Services</h3>
              <div className="stat-value">{stats.active_services}</div>
            </div>
            <div className="stat-card">
              <h3>Healthy Services</h3>
              <div className="stat-value">{stats.healthy_services}</div>
            </div>
            <div className="stat-card">
              <h3>Unhealthy Services</h3>
              <div className="stat-value">{stats.unhealthy_services}</div>
            </div>
            <div className="stat-card">
              <h3>Uptime Percentage</h3>
              <div className="stat-value">{stats.uptime_percentage}%</div>
            </div>
            <div className="stat-card">
              <h3>Avg Response Time</h3>
              <div className="stat-value">
                {stats.average_response_time_ms !== null 
                  ? `${stats.average_response_time_ms} ms` 
                  : 'N/A'}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Services Table */}
      <h2>Services ({services.length})</h2>
      {services.length === 0 ? (
        <p>No services are being monitored.</p>
      ) : (
        <div>
          <div className="services-header">
            <div>Name</div>
            <div>URL</div>
            <div>Status</div>
            <div>Last Checked</div>
            <div>Response Time</div>
          </div>
          <div className="services-body">
            {services.map((service: any) => {
              const health = healthMap.get(service.name);
              const isHealthy = health ? health.is_healthy : false;
              return (
                <div key={service.id} className="service-row">
                  <div>{service.name}</div>
                  <div>{service.url}</div>
                  <div className={isHealthy ? 'status-healthy' : 'status-unhealthy'}>
                    {isHealthy ? 'Healthy' : 'Unhealthy'}
                  </div>
                  <div className="last-checked">
                    {health ? new Date(health.last_check_time).toLocaleString() : 'Never'}
                  </div>
                  <div className="response-time">
                    {health && health.last_response_time_ms !== null 
                      ? `${health.last_response_time_ms} ms` 
                      : 'N/A'}
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
};

export default Monitoring;
