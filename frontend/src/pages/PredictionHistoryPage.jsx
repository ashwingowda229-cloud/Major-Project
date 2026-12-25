import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import { Clock, RefreshCw } from 'lucide-react';

export default function PredictionHistoryPage() {
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadHistory();
  }, []);

  async function loadHistory() {
    setLoading(true);
    try {
      const res = await api.getPredictionHistory();
      setHistory(res.data);
    } catch (err) {
      console.error('Failed to load prediction history:', err);
    } finally {
      setLoading(false);
    }
  }

  const days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];

  return (
    <div className="page-content">
      <div className="page-header">
        <h2 className="page-title">Prediction Execution History (SQLite Log)</h2>
        <p className="page-subtitle">
          Historical log of user-executed model predictions saved directly to the SQLite database.
        </p>
      </div>

      <div className="card">
        <div className="card-title">
          <span>Logged Inference Records</span>
          <button className="btn btn-secondary" onClick={loadHistory}>
            <RefreshCw size={14} />
            <span>Refresh Logs</span>
          </button>
        </div>

        {history.length > 0 ? (
          <table className="data-table">
            <thead>
              <tr>
                <th>Record ID</th>
                <th>Model Architecture</th>
                <th>Hour</th>
                <th>Day</th>
                <th>Temp</th>
                <th>Rain</th>
                <th>Predicted Volume</th>
                <th>Execution Timestamp</th>
              </tr>
            </thead>
            <tbody>
              {history.map((r) => (
                <tr key={r.id}>
                  <td>#{r.id}</td>
                  <td style={{ fontWeight: 600 }}>{r.model_name}</td>
                  <td>{r.hour}:00</td>
                  <td>{days[r.day_of_week] || r.day_of_week}</td>
                  <td>{r.temp_celsius}°C</td>
                  <td>{r.rain_1h} mm</td>
                  <td style={{ fontWeight: 700, color: '#2563eb' }}>
                    {r.predicted_volume?.toLocaleString()} veh/h
                  </td>
                  <td style={{ fontSize: '12px', color: '#64748b' }}>{r.created_at}</td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <div style={{ textAlign: 'center', padding: '32px', color: '#94a3b8' }}>
            No prediction runs logged yet. Execute a prediction from the Traffic Prediction page to generate logs.
          </div>
        )}
      </div>
    </div>
  );
}
