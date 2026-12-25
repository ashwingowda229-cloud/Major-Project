import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import { Layers, Play, CheckCircle } from 'lucide-react';

export default function MultiIntersectionCoordination() {
  const [cycleLength, setCycleLength] = useState(120);
  const [speedKmh, setSpeedKmh] = useState(45.0);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    runCoordination();
  }, []);

  async function runCoordination() {
    setLoading(true);
    try {
      const res = await api.coordinateCorridor({
        cycle_length: parseInt(cycleLength),
        progression_speed_kmh: parseFloat(speedKmh),
      });
      setData(res.data);
    } catch (err) {
      console.error('Coordination failed:', err);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="page-content">
      <div className="page-header">
        <h2 className="page-title">Module 10: Multi-Intersection Corridor Coordination</h2>
        <p className="page-subtitle">
          Synchronizes consecutive arterial junctions using green-wave progression offsets, reducing repeated stops.
        </p>
      </div>

      <div className="callout callout-info">
        <strong>Green Wave Progression Principle:</strong> By offsetting the green initiation at consecutive junctions by the physical vehicle travel time (Travel Time = Distance / Speed), arterial platoons can traverse multiple intersections without stopping.
      </div>

      {/* Inputs */}
      <div className="card" style={{ marginBottom: '24px' }}>
        <div className="card-title">Corridor Parameters</div>
        <div className="grid-3" style={{ alignItems: 'flex-end' }}>
          <div className="form-group">
            <label className="form-label">Coordinated Cycle Length: {cycleLength}s</label>
            <input type="range" min="80" max="150" value={cycleLength} onChange={(e) => setCycleLength(e.target.value)} style={{ width: '100%' }} />
          </div>
          <div className="form-group">
            <label className="form-label">Progression Design Speed: {speedKmh} km/h</label>
            <input type="range" min="30" max="60" step="5" value={speedKmh} onChange={(e) => setSpeedKmh(e.target.value)} style={{ width: '100%' }} />
          </div>
          <div className="form-group">
            <button className="btn btn-primary" onClick={runCoordination} disabled={loading} style={{ width: '100%' }}>
              <Play size={14} />
              <span>{loading ? 'Calculating Offsets...' : 'Recalculate Offsets'}</span>
            </button>
          </div>
        </div>
      </div>

      {data && (
        <>
          {/* Benefits Cards */}
          <div className="grid-3" style={{ marginBottom: '24px' }}>
            <div className="kpi-card">
              <div className="kpi-label">Corridor Stop Reduction</div>
              <div className="kpi-value" style={{ color: '#16a34a' }}>
                -{data.coordination_benefits.stop_reduction_percent}%
              </div>
              <div className="kpi-sub">
                From {data.coordination_benefits.uncoordinated_stops_per_vehicle} down to {data.coordination_benefits.coordinated_stops_per_vehicle} stops/veh
              </div>
            </div>

            <div className="kpi-card">
              <div className="kpi-label">Arterial Delay Reduction</div>
              <div className="kpi-value" style={{ color: '#2563eb' }}>
                -{data.coordination_benefits.arterial_delay_reduction_percent}%
              </div>
              <div className="kpi-sub">
                From {data.coordination_benefits.uncoordinated_arterial_delay_sec}s down to {data.coordination_benefits.coordinated_arterial_delay_sec}s
              </div>
            </div>

            <div className="kpi-card">
              <div className="kpi-label">Green Wave Window</div>
              <div className="kpi-value" style={{ color: '#d97706' }}>
                {data.green_wave_bandwidth_sec}s
              </div>
              <div className="kpi-sub">Continuous arterial progression bandwidth</div>
            </div>
          </div>

          {/* Junctions Table */}
          <div className="card">
            <div className="card-title">Coordinated Junction Timing Plan & Offset Schedule</div>
            <table className="data-table">
              <thead>
                <tr>
                  <th>Junction ID</th>
                  <th>Intersection Name</th>
                  <th>Spacing from Prior</th>
                  <th>Travel Time</th>
                  <th>Synchronized Offset</th>
                  <th>Arterial Green Duration</th>
                  <th>Progression Green Window</th>
                </tr>
              </thead>
              <tbody>
                {data.junctions.map((j) => (
                  <tr key={j.intersection_id}>
                    <td style={{ fontWeight: 600 }}>{j.intersection_id}</td>
                    <td>{j.intersection_name}</td>
                    <td>{j.distance_from_prev_m} m</td>
                    <td>{j.segment_travel_time_sec} s</td>
                    <td style={{ fontWeight: 700, color: '#2563eb' }}>{j.offset_seconds}s</td>
                    <td>{j.arterial_green_seconds}s</td>
                    <td>
                      <span className="badge badge-low">
                        [{j.phase_window_start}s — {j.phase_window_end}s]
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
}
