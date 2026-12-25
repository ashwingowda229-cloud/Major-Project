import React from 'react';
import { Info, CheckCircle, ArrowRight } from 'lucide-react';
import { PROJECT_TITLE, PROJECT_SUBTITLE } from '../utils/constants';

export default function AboutProject() {
  return (
    <div className="page-content">
      <div className="page-header">
        <h2 className="page-title">Project Overview & Academic Documentation</h2>
        <p className="page-subtitle">{PROJECT_SUBTITLE}</p>
      </div>

      <div className="card" style={{ marginBottom: '24px' }}>
        <div className="card-title">Official Project Title</div>
        <div style={{ fontSize: '20px', fontWeight: 800, color: '#2563eb', marginBottom: '8px' }}>
          {PROJECT_TITLE}
        </div>
        <p style={{ fontSize: '13px', color: '#475569', lineHeight: 1.6 }}>
          This major project develops an end-to-end intelligent transportation management system that combines supervised machine learning forecasting, genetic algorithm heuristic signal control, micro-simulation validation, and congestion-aware shortest-path rerouting to alleviate urban traffic bottlenecks in smart cities.
        </p>
      </div>

      <div className="grid-2" style={{ marginBottom: '24px' }}>
        <div className="card">
          <div className="card-title">Phase-1 Implemented Modules (Completed & Verified)</div>
          <ul style={{ paddingLeft: '20px', fontSize: '13px', color: '#334155', lineHeight: 1.8 }}>
            <li><strong>Module 1:</strong> UCI Metro Dataset Preprocessing & Outlier Handling</li>
            <li><strong>Module 2:</strong> Anti-Leakage Chronological Feature Engineering (24 Features)</li>
            <li><strong>Module 3:</strong> ML Traffic Volume Prediction (Linear, Random Forest, XGBoost)</li>
            <li><strong>Module 4:</strong> 3-Tier Congestion Classification (Low, Medium, High Traffic)</li>
            <li><strong>Module 5:</strong> Model Benchmarking, Confusion Matrix & Feature Explainability</li>
            <li><strong>Module 6:</strong> Traffic Analytics & Congestion Hotspot Detection</li>
            <li><strong>Module 7:</strong> Interactive OpenStreetMap & Leaflet Geospatial View</li>
            <li><strong>Module 8:</strong> Real-time Open-Meteo Weather Integration & Friction Impact</li>
            <li><strong>Module 9:</strong> Python Genetic Algorithm 4-Phase Signal Optimization</li>
            <li><strong>Module 10:</strong> Multi-Intersection Green Wave Offset Coordination</li>
            <li><strong>Module 11:</strong> Eclipse SUMO Micro-Simulation Architecture & TraCI Controller</li>
            <li><strong>Module 12:</strong> Before-and-After Performance Evaluation (78.1% Wait Reduction)</li>
            <li><strong>Module 13:</strong> NetworkX & Dijkstra Congestion-Aware Route Recommendation</li>
            <li><strong>Module 14:</strong> Comprehensive 21-Page React + Vite Dashboard & Reports</li>
            <li><strong>Module 15:</strong> FastAPI Backend & SQLite Relational Persistence (12 Tables)</li>
          </ul>
        </div>

        <div className="card">
          <div className="card-title">Phase-2 Planned Future Scope (~30% Scope)</div>
          <ul style={{ paddingLeft: '20px', fontSize: '13px', color: '#64748b', lineHeight: 1.8 }}>
            <li>Continuous live traffic sensor ingestion via streaming Kafka/MQTT pipelines.</li>
            <li>Advanced dynamic Green Wave coordination using Model Predictive Control (MPC).</li>
            <li>Deep Reinforcement Learning signal agents (DQN / PPO) with multi-agent coordination.</li>
            <li>Computer Vision vehicle detection and queue counting from CCTV video using YOLOv8.</li>
            <li>IoT edge sensor deployment using ESP32 microcontrollers and LoRaWAN.</li>
            <li>Spatio-Temporal Graph Convolutional Networks (STGCN) for network-wide forecasting.</li>
            <li>Emergency vehicle preemption (Priority Green Wave for ambulances and fire engines).</li>
            <li>Cloud containerization (Docker, Kubernetes) and CI/CD monitoring.</li>
          </ul>
        </div>
      </div>

      <div className="card">
        <div className="card-title">Technology Stack & Engineering Standards</div>
        <div className="grid-3" style={{ fontSize: '13px' }}>
          <div>
            <strong>Frontend:</strong> React 18, Vite, JavaScript, Recharts, Leaflet, OpenStreetMap, Lucide Icons.
          </div>
          <div>
            <strong>Backend & DB:</strong> Python 3.13, FastAPI, SQLAlchemy ORM, SQLite database, Pytest.
          </div>
          <div>
            <strong>ML & Optimization:</strong> Scikit-learn, XGBoost, Joblib, Python Genetic Algorithm, NetworkX, Eclipse SUMO TraCI.
          </div>
        </div>
      </div>
    </div>
  );
}
