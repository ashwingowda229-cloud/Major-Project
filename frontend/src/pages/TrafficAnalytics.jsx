import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  Cell,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  Legend,
} from 'recharts';
import { RefreshCw, Download } from 'lucide-react';

export default function TrafficAnalytics({ selectedCity = 'bengaluru' }) {
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadSummary();
  }, [selectedCity]);

  async function loadSummary() {
    setLoading(true);
    try {
      const res = await api.getAnalyticsSummary(selectedCity);
      setSummary(res.data);
    } catch (err) {
      console.error('Failed to load analytics summary:', err);
    } finally {
      setLoading(false);
    }
  }

  const freshness = summary?.freshness || {};
  const counts = summary?.database_record_counts || {};
  const roadComparisons = (summary?.road_comparisons || []).filter((r) => r.current_speed_kmh !== null);

  return (
    <div className="page-content">
      <div className="page-header">
        <div>
          <h2 className="page-title">Analytics Dashboard — {summary?.city?.name || selectedCity}</h2>
          <p className="page-subtitle">
            Database-backed traffic condition distributions, road-level speed comparisons, route logs, and data freshness metrics.
          </p>
        </div>
        <div style={{ display: 'flex', gap: '8px' }}>
          <a href={api.getDownloadUrl('predictions')} download className="btn btn-secondary" style={{ textDecoration: 'none' }}>
            <Download size={14} />
            <span>Export CSV</span>
          </a>
          <button className="btn btn-primary" onClick={loadSummary} disabled={loading}>
            <RefreshCw size={14} />
            <span>{loading ? 'Loading...' : 'Refresh Analytics'}</span>
          </button>
        </div>
      </div>

      {loading ? (
        <div className="skeleton" style={{ height: '360px' }} />
      ) : summary && (
        <>
          {/* Freshness & Database Volume KPIs */}
          <div className="grid-4" style={{ marginBottom: '20px' }}>
            <div className="kpi-card">
              <div className="kpi-label">Road Coverage</div>
              <div className="kpi-value" style={{ color: '#38bdf8' }}>
                {freshness.available_roads} / {freshness.total_roads}
              </div>
              <div className="kpi-sub">{freshness.unavailable_roads} corridors Unavailable (Grey)</div>
            </div>

            <div className="kpi-card">
              <div className="kpi-label">Mean Corridor Speed</div>
              <div className="kpi-value" style={{ color: '#4ade80' }}>
                {freshness.avg_speed_kmh !== null ? `${freshness.avg_speed_kmh} km/h` : 'Unavailable'}
              </div>
              <div className="kpi-sub">{summary.mode} • {summary.data_source}</div>
            </div>

            <div className="kpi-card">
              <div className="kpi-label">Stored Observations</div>
              <div className="kpi-value">{counts.traffic_observations?.toLocaleString() ?? 0}</div>
              <div className="kpi-sub">{counts.horizon_predictions ?? 0} horizon forecasts saved</div>
            </div>

            <div className="kpi-card">
              <div className="kpi-label">Optimization & Route Logs</div>
              <div className="kpi-value">
                {(counts.signal_optimizations ?? 0) + (counts.route_recommendations ?? 0)}
              </div>
              <div className="kpi-sub">
                {counts.signal_optimizations ?? 0} GA runs • {counts.route_recommendations ?? 0} route queries
              </div>
            </div>
          </div>

          {/* Congestion Distribution + Road-Level Speed Comparison */}
          <div className="grid-2" style={{ marginBottom: '20px' }}>
            <div className="card">
              <div className="card-title">Traffic Condition Distribution (All 5 Tiers)</div>
              <div style={{ height: '290px', width: '100%' }}>
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={summary.congestion_distribution} margin={{ top: 10, right: 20, left: 0, bottom: 10 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.12)" />
                    <XAxis dataKey="level" stroke="#94a3b8" fontSize={12} />
                    <YAxis stroke="#94a3b8" fontSize={12} allowDecimals={false} />
                    <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', color: '#f8fafc' }} />
                    <Bar dataKey="count" name="Corridors" radius={[6, 6, 0, 0]}>
                      {(summary.congestion_distribution || []).map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={entry.color} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="card">
              <div className="card-title">Road-Level Observed vs Free-Flow Speed</div>
              {roadComparisons.length > 0 ? (
                <div style={{ height: '290px', width: '100%' }}>
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={roadComparisons.slice(0, 8)} margin={{ top: 10, right: 20, left: 0, bottom: 15 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.12)" />
                      <XAxis dataKey="road_id" stroke="#94a3b8" fontSize={11} />
                      <YAxis stroke="#94a3b8" fontSize={11} />
                      <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', color: '#f8fafc' }} />
                      <Legend />
                      <Bar dataKey="current_speed_kmh" fill="#38bdf8" name="Current Speed (km/h)" radius={[4, 4, 0, 0]} />
                      <Bar dataKey="free_flow_speed_kmh" fill="#475569" name="Free-Flow (km/h)" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <div style={{ padding: '40px', textAlign: 'center', color: '#94a3b8', fontSize: '13px' }}>
                  No speed readings available for {summary.city?.name}.
                </div>
              )}
            </div>
          </div>

          {/* Route Comparison Logs & Signal Optimization Logs */}
          <div className="grid-2">
            <div className="card">
              <div className="card-title">Recent Route Comparison Analytics (SQLite)</div>
              {summary.route_analytics?.length > 0 ? (
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Corridor Pair</th>
                      <th>Distance</th>
                      <th>Fastest ETA</th>
                      <th>Time Saved</th>
                    </tr>
                  </thead>
                  <tbody>
                    {summary.route_analytics.slice(0, 8).map((r) => (
                      <tr key={r.id}>
                        <td style={{ fontWeight: 600 }}>{r.route}</td>
                        <td>{r.distance_km} km</td>
                        <td>{r.fastest_time_sec}s</td>
                        <td style={{ color: '#4ade80', fontWeight: 600 }}>-{r.time_saved_sec}s</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              ) : (
                <div style={{ padding: '24px', textAlign: 'center', color: '#94a3b8', fontSize: '12.5px' }}>
                  No route queries logged yet. Run a query in Smart Route Planner.
                </div>
              )}
            </div>

            <div className="card">
              <div className="card-title">Signal Optimization Performance Logs (SQLite)</div>
              {summary.optimization_performance?.length > 0 ? (
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Intersection</th>
                      <th>Baseline Delay</th>
                      <th>Optimized Delay</th>
                      <th>Reduction</th>
                    </tr>
                  </thead>
                  <tbody>
                    {summary.optimization_performance.slice(0, 8).map((o) => (
                      <tr key={o.id}>
                        <td style={{ fontWeight: 600 }}>{o.intersection_id}</td>
                        <td style={{ color: '#f87171' }}>{o.baseline_delay_sec}s</td>
                        <td style={{ color: '#4ade80', fontWeight: 600 }}>{o.optimized_delay_sec}s</td>
                        <td style={{ color: '#38bdf8', fontWeight: 700 }}>{o.improvement_percent}%</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              ) : (
                <div style={{ padding: '24px', textAlign: 'center', color: '#94a3b8', fontSize: '12.5px' }}>
                  No signal optimization runs recorded yet.
                </div>
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
