import React from 'react';
import Layout from '../components/Layout';

const Home: React.FC = () => {
  return (
    <Layout>
      <h2>Welcome to the Multi-Cloud Disaster Recovery Platform</h2>
      <p>
        This platform provides automated disaster recovery capabilities between
        AWS (primary) and Azure (secondary) environments.
      </p>
      <div>
        <h3>Features:</h3>
        <ul>
          <li>Automatic failure detection</li>
          <li>Seamless failover and failback</li>
          <li>Data synchronization between clouds</li>
          <li>Comprehensive monitoring and alerting</li>
          <li>RESTful API for management</li>
        </ul>
      </div>
    </Layout>
  );
};

export default Home;