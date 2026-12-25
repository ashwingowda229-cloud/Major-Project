import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import { PlayCircle, CheckCircle, AlertTriangle, Terminal, RefreshCw } from 'lucide-react';

export default function SumoSimulation({ onNavigate }) {
  const [sumoStatus, setSumoStatus] = useState(null);
  const [running, setRunning] = useState(false);
  const [simulationResult, setSimulationResult] = useState(null);

  useEffect(() => {
    checkStatus();
  }, []);

  async function checkStatus() {
    try {
      const res = await api.getSumoStatus();
      setSumoStatus(res.data);
    } catch (err) {
      console.error('Failed to get SUMO status:', err);
    }
  }

  async function handleRunSimulation() {
    setRunning(true);
    setSimulationResult(null);
    try {
      const res = await api.runSimulationBenchmark();
      setSimulationResult(res.data);
    } catch (err) {
      alert('Simulation execution failed: ' + (err.response?.data?.detail || err.message));
    } finally {
      setRunning(false);
    }
  }

  return (
    <div className="page-content">
      <div className="page-header">
        <h2 className="page-title">Module 11: Eclipse SUMO Micro-Simulation</h2>
        <p className="page-subtitle">
          Integrates Eclipse SUMO / TraCI micro-simulation for microscopic vehicle-by-vehicle validation of optimized signals.
        </p>
      </div>

      {/* SUMO Environment Detection Card */}
      <div className="card" style={{ marginBottom: '24px' }}>
        <div className="card-title">
          <span>SUMO Simulator Environment Verification</span>
          <button className="btn btn-secondary" onClick={checkStatus}>
            <RefreshCw size={14} />
            <span>Re-check Environment</span>
          </button>
        </div>

        {sumoStatus ? (
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '12px' }}>
              <span
                style={{
                  display: 'inline-block',
                  width: '12px',
                  height: '12px',
                  borderRadius: '50%',
                  backgroundColor: sumoStatus.is_installed ? '#16a34a' : '#d97706',
                }}
              />
              <strong style={{ fontSize: '15px' }}>
                {sumoStatus.is_installed ? 'Eclipse SUMO Detected & Ready' : 'SUMO Binary Not Detected (Analytical Fallback Active)'}
              </strong>
            </div>

            {!sumoStatus.is_installed && (
              <div style={{ padding: '14px', backgroundColor: '#f8fafc', borderRadius: '6px', border: '1px solid #e2e8f0', fontSize: '12px', color: '#334155' }}>
                <div style={{ fontWeight: 600, color: '#0f172a', marginBottom: '6px' }}>
                  Windows Installation Instructions:
                </div>
                <pre style={{ whiteSpace: 'pre-wrap', fontFamily: 'monospace', fontSize: '12px', color: '#475569' }}>
                  {sumoStatus.instructions}
                </pre>
                <p style={{ marginTop: '10px', color: '#64748b' }}>
                  <em>Note: When SUMO is not installed, the system automatically uses a deterministic second-by-second analytical micro-simulation benchmark modeling the exact same network vehicle schedule and queue dynamics.</em>
                </p>
              </div>
            )}
          </div>
        ) : (
          <div>Detecting SUMO environment...</div>
        )}
      </div>

      {/* Simulation Execution Controls */}
      <div className="card" style={{ marginBottom: '24px' }}>
        <div className="card-title">Run Comparative Micro-Simulation Benchmark</div>
        <p style={{ fontSize: '13px', color: '#64748b', marginBottom: '16px' }}>
          Simulates 3,600 seconds (1 hour) of peak traffic (1,650 vehicles) under two identical scenarios:
          <strong> Scenario A: Baseline Fixed-Time</strong> vs <strong>Scenario B: GA-Optimized Adaptive Timings</strong>.
        </p>

        <button className="btn btn-primary" onClick={handleRunSimulation} disabled={running}>
          <PlayCircle size={16} />
          <span>{running ? 'Executing 3600-Second Micro-Simulation...' : 'Execute 1-Hour Comparative Simulation'}</span>
        </button>

        {simulationResult && (
          <div style={{ marginTop: '20px', padding: '16px', backgroundColor: '#f0fdf4', borderRadius: '8px', border: '1px solid #bbf7d0' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
              <span style={{ fontWeight: 700, color: '#166534', fontSize: '15px' }}>
                ✓ Micro-Simulation Completed Successfully
              </span>
              <button className="btn btn-secondary" onClick={() => onNavigate('evaluation')}>
                View Full Before-and-After Analysis
              </button>
            </div>
            <div style={{ fontSize: '13px', color: '#334155' }}>
              Engine: <strong>{simulationResult.optimized_scenario.engine}</strong>
            </div>
            <div style={{ fontSize: '13px', color: '#334155', marginTop: '4px' }}>
              Waiting Time Reduction: <strong>{simulationResult.percentage_improvements.waiting_time_reduction_percent}%</strong> •
              Queue Length Reduction: <strong>{simulationResult.percentage_improvements.queue_length_reduction_percent}%</strong> •
              Throughput: <strong>{simulationResult.optimized_scenario.total_vehicles_served}</strong> vehicles served.
            </div>
          </div>
        )}
      </div>

      {/* Network Files Card */}
      <div className="card">
        <div className="card-title">SUMO Network Definition Artifacts</div>
        <table className="data-table">
          <thead>
            <tr>
              <th>File Path</th>
              <th>Description</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td style={{ fontFamily: 'monospace' }}>simulation/networks/corridor_4way.net.xml</td>
              <td>4-way urban intersection network with dedicated turning lanes and 4-phase traffic light logic J0.</td>
              <td><span className="badge badge-low">Configured</span></td>
            </tr>
            <tr>
              <td style={{ fontFamily: 'monospace' }}>simulation/routes/traffic_routes.rou.xml</td>
              <td>Vehicle types, turning route definitions, and peak demand flows (1,650 veh/h over 3600s).</td>
              <td><span className="badge badge-low">Configured</span></td>
            </tr>
            <tr>
              <td style={{ fontFamily: 'monospace' }}>simulation/configs/corridor.sumocfg</td>
              <td>SUMO configuration tying network, routes, and 1.0s step length together.</td>
              <td><span className="badge badge-low">Configured</span></td>
            </tr>
            <tr>
              <td style={{ fontFamily: 'monospace' }}>simulation/traci_controller.py</td>
              <td>Python TraCI socket runner injecting dynamic signal phases and collecting waiting times.</td>
              <td><span className="badge badge-low">Tested & Verified</span></td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  );
}
