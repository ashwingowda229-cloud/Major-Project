import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import { AlertTriangle, MapPin } from 'lucide-react';

export default function CongestionHotspots() {
  const [hour, setHour] = useState(17);
  const [hotspots, setHotspots] = useState([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    loadHotspots();
  }, [hour]);

  async function loadHotspots() {
    setLoading(true);
    try {
      const res = await api.getHotspots(hour);
      setHotspots(res.data);
    } catch (err) {
      console.error('Failed to load hotspots:', err);
    } finally {
      setLoading(false);
    }
  }

  const getSeverityBadge = (sev) => {
    if (sev === 'Critical') return 'badge-critical';
    if (sev === 'High') return 'badge-high';
    if (sev === 'Moderate') return 'badge-medium';
    return 'badge-low';
  };

  return (
    <div className="page-content">
      <div className="page-header">
        <h2 className="page-title">Module 6 (Sub-part): Congestion Hotspot Identification</h2>
        <p className="page-subtitle">
          Evaluates Volume-to-Capacity ratios, speed deficits, and queue length accumulation to identify bottlenecks.
        </p>
      </div>

      <div className="card" style={{ marginBottom: '24px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <div>
            <div style={{ fontWeight: 600, fontSize: '14px' }}>Filter by Observation Time</div>
            <div style={{ fontSize: '12px', color: '#64748b' }}>Simulated sensor evaluation for hour {hour}:00</div>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px', width: '300px' }}>
            <span style={{ fontSize: '13px', fontWeight: 600 }}>{hour}:00</span>
            <input
              type="range"
              min="0"
              max="23"
              value={hour}
              onChange={(e) => setHour(parseInt(e.target.value))}
              style={{ width: '100%' }}
            />
          </div>
        </div>
      </div>

      <div className="card">
        <div className="card-title">Identified Hotspots & Bottleneck Severity Rankings</div>
        <table className="data-table">
          <thead>
            <tr>
              <th>Intersection Node</th>
              <th>Coordinates</th>
              <th>Avg Volume</th>
              <th>Speed</th>
              <th>Queue</th>
              <th>Delay</th>
              <th>Congestion Index</th>
              <th>Severity</th>
              <th>Recommended Traffic Engineering Action</th>
            </tr>
          </thead>
          <tbody>
            {hotspots.map((h) => (
              <tr key={h.intersection_id}>
                <td style={{ fontWeight: 600 }}>{h.intersection_name}</td>
                <td style={{ fontSize: '12px', color: '#64748b' }}>
                  {h.latitude.toFixed(4)}, {h.longitude.toFixed(4)}
                </td>
                <td>{h.avg_volume} veh/15m</td>
                <td style={{ fontWeight: 600, color: h.avg_speed_kmh < 25 ? '#dc2626' : '#16a34a' }}>
                  {h.avg_speed_kmh} km/h
                </td>
                <td>{h.avg_queue_m} m</td>
                <td>{h.avg_delay_sec} s</td>
                <td style={{ fontWeight: 700, color: '#0f172a' }}>{h.congestion_index}</td>
                <td>
                  <span className={`badge ${getSeverityBadge(h.severity)}`}>
                    {h.severity}
                  </span>
                </td>
                <td style={{ fontSize: '12px', color: '#334155', maxWidth: '300px' }}>
                  {h.recommended_action}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
