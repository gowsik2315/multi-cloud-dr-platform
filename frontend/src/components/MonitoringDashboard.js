import React, { useState, useEffect } from 'react';
import monitoringService from '../services/monitoringService';

const MonitoringDashboard = () => {
  const [services, setServices] = useState([]);
  const [healthStatus, setHealthStatus] = useState([]);
  const [cloudStatus, setCloudStatus] = useState(null);
  const [failoverHistory, setFailoverHistory] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [serviceLoading, setServiceLoading] = useState(false);

  const fetchData = async () => {
    try {
      setLoading(true);
      setError(null);

      const [servicesData, statusData, cloudStatusData, historyData] = await Promise.all([
        monitoringService.getServices(true),
        monitoringService.getHealthStatus(),
        monitoringService.getCloudStatus(),
        monitoringService.getFailoverHistory(0, 10, 24) // Last 10 events in 24 hours
      ]);

      setServices(servicesData);
      setHealthStatus(statusData);
      setCloudStatus(cloudStatusData);
      setFailoverHistory(historyData.events || []);
    } catch (err) {
      setError(err.message || 'Failed to fetch data');
    } finally {
      setLoading(false);
    }
  };

  const handleSimulateAwsFailure = async () => {
    setServiceLoading(true);
    try {
      await monitoringService.simulateAwsFailure();
      // Refresh data after simulation
      await fetchData();
    } catch (err) {
      setError(err.message || 'Failed to simulate AWS failure');
    } finally {
      setServiceLoading(false);
    }
  };

  const handleSimulateAwsRecovery = async () => {
    setServiceLoading(true);
    try {
      await monitoringService.simulateAwsRecovery();
      // Refresh data after simulation
      await fetchData();
    } catch (err) {
      setError(err.message || 'Failed to simulate AWS recovery');
    } finally {
      setServiceLoading(false);
    }
  };

  const handleSimulateAzureFailure = async () => {
    setServiceLoading(true);
    try {
      await monitoringService.simulateAzureFailure();
      // Refresh data after simulation
      await fetchData();
    } catch (err) {
      setError(err.message || 'Failed to simulate Azure failure');
    } finally {
      setServiceLoading(false);
    }
  };

  const handleSimulateAzureRecovery = async () => {
    setServiceLoading(true);
    try {
      await monitoringService.simulateAzureRecovery();
      // Refresh data after simulation
      await fetchData();
    } catch (err) {
      setError(err.message || 'Failed to simulate Azure recovery');
    } finally {
      setServiceLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 5000); // Update every 5 seconds as required
    return () => clearInterval(interval);
  }, []);

  if (loading) return <div>Loading...</div>;
  if (error) return <div>Error: {error}</div>;

  return (
    <div className="monitoring-dashboard">
      <h1>Multi-Cloud Disaster Recovery Dashboard</h1>

      {/* Cloud Status Section */}
      <div className="stats-section">
        <h2>Cloud Status</h2>
        <div className="stats-grid">
          <div className="stat-card">
            <h3>Active Cloud</h3>
            <div className="stat-value">{cloudStatus?.active_cloud || 'Loading...'}</div>
          </div>
          <div className="stat-card">
            <h3>AWS Status</h3>
            <div className="stat-value {cloudStatus?.aws_status === 'UP' ? 'status-healthy' : 'status-unhealthy'}">
              {cloudStatus?.aws_status || 'Loading...'}
            </div>
          </div>
          <div className="stat-card">
            <h3>Azure Status</h3>
            <div className="stat-value {cloudStatus?.azure_status === 'UP' ? 'status-healthy' : 'status-unhealthy'}">
              {cloudStatus?.azure_status || 'Loading...'}
            </div>
          </div>
          <div className="stat-card">
            <h3>Last Check</h3>
            <div className="stat-value">
              {cloudStatus?.last_check ? new Date(cloudStatus.last_check).toLocaleTimeString() : 'Loading...'}
            </div>
          </div>
        </div>
      </div>

      {/* Simulation Controls */}
      <div className="stats-section">
        <h2>Simulation Controls</h2>
        <div style={{ display: 'flex', gap: '10px', flexWrap: 'wrap' }}>
          <button
            onClick={handleSimulateAwsFailure}
            disabled={serviceLoading}
            style={{ backgroundColor: '#ff4444', color: 'white' }}
          >
            Simulate AWS Failure
          </button>
          <button
            onClick={handleSimulateAwsRecovery}
            disabled={serviceLoading}
            style={{ backgroundColor: '#44ff44', color: 'white' }}
          >
            Simulate AWS Recovery
          </button>
          <button
            onClick={handleSimulateAzureFailure}
            disabled={serviceLoading}
            style={{ backgroundColor: '#ff4444', color: 'white' }}
          >
            Simulate Azure Failure
          </button>
          <button
            onClick={handleSimulateAzureRecovery}
            disabled={serviceLoading}
            style={{ backgroundColor: '#4444ff', color: 'white' }}
          >
            Simulate Azure Recovery
          </button>
        </div>
      </div>

      {/* Services Section */}
      <div className="services-section">
        <h2>Monitored Services ({services.length})</h2>
        <div className="services-table">
          <div className="services-header">
            <div>Service</div>
            <div>Status</div>
            <div>Last Checked</div>
            <div>Response Time</div>
          </div>
          <div className="services-body">
            {services.map(service => {
              const status = healthStatus.find(s => s.service_name === service.name);
              const isHealthy = status ? status.is_healthy : null;
              return (
                <div className="service-row" key={service.id}>
                  <div className="service-name">{service.name}</div>
                  <div className={isHealthy ? 'status-healthy' : 'status-unhealthy'}>
                    {isHealthy ? 'Healthy' : 'Unhealthy'}
                  </div>
                  <div className="last-checked">
                    {status ? new Date(status.last_check_time).toLocaleTimeString() : 'Never'}
                  </div>
                  <div className="response-time">
                    {status && status.last_response_time_ms !== null ? `${status.last_response_time_ms}ms` : 'N/A'}
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </div>

      {/* Failover History Section */}
      <div className="history-section">
        <h2>Failover History (Last 24 Hours)</h2>
        {failoverHistory.length === 0 ? (
          <p>No failover events in the last 24 hours.</p>
        ) : (
          <div className="history-table">
            <div className="history-header">
              <div>Time</div>
              <div>Transition</div>
              <div>Triggered By</div>
              <div>Reason</div>
            </div>
            <div className="history-body">
              {failoverHistory.map(event => (
                <div className="history-row" key={event.id}>
                  <div className="timestamp">
                    {new Date(event.timestamp).toLocaleString()}
                  </div>
                  <div className="transition">
                    {event.previous_cloud} → {event.new_cloud}
                  </div>
                  <div className="triggered-by">
                    {event.triggered_by === 'AUTOMATED' ? 'Automatic' : 'Manual'}
                  </div>
                  <div className="reason">
                    {event.trigger_reason}
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default MonitoringDashboard;