import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import { History, RefreshCw } from 'lucide-react';

export default function SimulationHistoryPage() {
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadHistory();
  }, []);

  async function loadHistory() {
    setLoading(true);
    try {
      const res = await api.getSimulationHistory();
      setHistory(res.data);
    } catch (err) {
      console.error('Failed to load simulation history:', err);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="page-content">
      <div className="page-header">
        <h2 className="page-title">Simulation Benchmark Run History (SQLite Log)</h2>
        <p className="page-subtitle">
          Historical records of 1-hour micro-simulation benchmark executions stored in the database.
        </p>
      </div>

      <div className="card">
        <div className="card-title">
          <span>Executed Simulation Benchmark Runs</span>
          <button className="btn btn-secondary" onClick={loadHistory}>
            <RefreshCw size={14} />
            <span>Refresh History</span>
          </button>
        </div>

        {history.length > 0 ? (
          <table className="data-table">
            <thead>
              <tr>
                <th>Run ID</th>
                <th>Scenario Description</th>
                <th>Engine</th>
                <th>Vehicles Served</th>
                <th>Avg Waiting Time</th>
                <th>Avg Queue</th>
                <th>Total Halts</th>
                <th>Timestamp</th>
              </tr>
            </thead>
            <tbody>
              {history.map((r) => (
                <tr key={r.id}>
                  <td>#{r.id}</td>
                  <td style={{ fontWeight: 600 }}>{r.scenario_type}</td>
                  <td style={{ fontSize: '12px' }}>{r.engine}</td>
                  <td style={{ fontWeight: 700, color: '#16a34a' }}>{r.total_vehicles_served}</td>
                  <td style={{ fontWeight: 600 }}>{r.avg_waiting_time_sec} s</td>
                  <td>{r.avg_queue_length_veh} veh</td>
                  <td>{r.total_vehicle_stops}</td>
                  <td style={{ fontSize: '12px', color: '#64748b' }}>{r.created_at}</td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <div style={{ textAlign: 'center', padding: '32px', color: '#94a3b8' }}>
            No simulation runs logged yet. Execute a benchmark from the SUMO Simulation page to record runs.
          </div>
        )}
      </div>
    </div>
  );
}
