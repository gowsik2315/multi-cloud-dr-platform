import React from 'react';
import './App.css';
import Home from './pages/Home';
import Monitoring from './pages/Monitoring';
import { BrowserRouter as Router, Routes, Route, Link } from 'react-router-dom';

function App() {
  return (
    <Router>
      <div className="App">
        <header className="App-header">
          <h1>Multi-Cloud Disaster Recovery Platform</h1>
          <nav>
            <Link to="/">Home</Link>
            <Link to="/monitoring">Monitoring</Link>
          </nav>
        </header>
        <main>
          <Routes>
            <Route path="/" element={<Home />} />
            <Route path="/monitoring" element={<Monitoring />} />
          </Routes>
        </main>
      </div>
    </Router>
  );
}

export default App;
