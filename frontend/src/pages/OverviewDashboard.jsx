import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import TrafficMap from '../components/TrafficMap';
import { TRAFFIC_LEGEND } from '../utils/constants';
import {
  Map,
  Search,
  Navigation,
  TrendingUp,
  BarChart2,
  Sliders,
  Radio,
  ArrowRight,
  AlertCircle,
} from 'lucide-react';

export default function OverviewDashboard({ selectedCity = 'bengaluru', onNavigate }) {
  const [liveData, setLiveData] = useState(null);
  const [predData, setPredData] = useState(null);
  const [analytics, setAnalytics] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    loadCommandCenter();
  }, [selectedCity]);

  async function loadCommandCenter() {
    setLoading(true);
    setError(null);
    try {
      const [liveRes, predRes, analyticsRes] = await Promise.all([
        api.getLiveTraffic(selectedCity),
        api.getHorizonPredictions(null, selectedCity),
        api.getAnalyticsSummary(selectedCity),
      ]);
      setLiveData(liveRes.data);
      setPredData(predRes.data);
      setAnalytics(analyticsRes.data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load command center metrics.');
    } finally {
      setLoading(false);
    }
  }

  const city = liveData?.city;
  const summary = liveData?.summary || {};
  const breakdown = summary.congestion_breakdown || {};
  const predictions = predData?.predictions || [];
  const roads = liveData?.roads || [];

  const quickSections = [
    { id: 'map', title: 'Traffic Map', icon: Map, desc: 'Inspect traffic-colored Bengaluru roads, live timestamps, and coverage status.', color: '#38bdf8' },
    { id: 'search', title: 'Location Search', icon: Search, desc: 'Search roads, junctions & areas via geocoding and analyze road conditions.', color: '#22c55e' },
    { id: 'routes', title: 'Smart Route Planner', icon: Navigation, desc: 'Compare best route and up to 2 alternatives weighted by current traffic.', color: '#a855f7' },
    { id: 'prediction', title: 'Traffic Prediction', icon: TrendingUp, desc: 'View 15-, 30-, and 60-minute forecasts alongside validation status.', color: '#eab308' },
    { id: 'analytics', title: 'Analytics Dashboard', icon: BarChart2, desc: 'Explore road comparisons, observation history, and signal savings.', color: '#f97316' },
    { id: 'optimization', title: 'Signal Optimization', icon: Sliders, desc: 'Run Genetic Algorithm phase optimization & inspect SUMO validation.', color: '#ec4899' },
  ];

  return (
    <div className="page-content">
      <div className="page-header">
        <div>
          <h2 className="page-title">Smart City Command Center — {city?.name || selectedCity}</h2>
          <p className="page-subtitle">
            {city?.status_note || 'Phase 1 Pilot'} • Real-time traffic status, corridor predictions, and intelligent control overview.
          </p>
        </div>
        <button className="btn btn-secondary" onClick={loadCommandCenter} disabled={loading}>
          <Radio size={14} />
          <span>{loading ? 'Refreshing...' : 'Refresh Overview'}</span>
        </button>
      </div>

      {error && (
        <div className="callout callout-warning" style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <AlertCircle size={16} />
          <span>{error}</span>
        </div>
      )}

      {liveData && (
        <div className={`callout ${liveData.is_live ? 'callout-success' : 'callout-warning'}`}>
          <strong>{liveData.is_live ? 'Live Traffic Feed Active:' : 'Demonstration Mode Active:'}</strong>{' '}
          {liveData.coverage_message}
          {liveData.last_updated && (
            <span style={{ marginLeft: '8px', opacity: 0.85, fontSize: '12px' }}>
              (Updated: {new Date(liveData.last_updated).toLocaleTimeString()})
            </span>
          )}
        </div>
      )}

      {/* Top KPI Cards */}
      {loading ? (
        <div className="grid-4" style={{ marginBottom: '24px' }}>
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="skeleton" style={{ height: '108px' }} />
          ))}
        </div>
      ) : (
        <div className="grid-4" style={{ marginBottom: '24px' }}>
          <div className="kpi-card">
            <div className="kpi-label">Current Traffic Status</div>
            <div className="kpi-value" style={{ fontSize: '21px', color: liveData?.is_live ? '#4ade80' : '#facc15' }}>
              {liveData?.mode || 'Unavailable'}
            </div>
            <div className="kpi-sub">{liveData?.data_source || 'No active provider'}</div>
          </div>

          <div className="kpi-card">
            <div className="kpi-label">Monitored Roads</div>
            <div className="kpi-value" style={{ color: '#38bdf8' }}>
              {summary.available_roads ?? 0} / {summary.total_roads ?? 0}
            </div>
            <div className="kpi-sub">
              {summary.unavailable_roads ?? 0} corridors marked Unavailable (Grey)
            </div>
          </div>

          <div className="kpi-card">
            <div className="kpi-label">Corridor Average Speed</div>
            <div className="kpi-value" style={{ color: '#4ade80' }}>
              {summary.avg_speed_kmh !== null && summary.avg_speed_kmh !== undefined
                ? `${summary.avg_speed_kmh} km/h`
                : 'Unavailable'}
            </div>
            <div className="kpi-sub">
              {liveData?.is_live ? 'Measured live speed average' : 'Demonstration corridor speed average'}
            </div>
          </div>

          <div className="kpi-card">
            <div className="kpi-label">Active Forecasts (15/30/60m)</div>
            <div className="kpi-value" style={{ color: '#c084fc' }}>
              {predictions.length * 3}
            </div>
            <div className="kpi-sub">
              {predData?.validated_for_city
                ? 'Validated Bengaluru ML Models'
                : 'Unvalidated Baseline (Pending >=100 Live Records)'}
            </div>
          </div>
        </div>
      )}

      {/* Map Preview + Congestion Summary & Recent Updates */}
      <div className="grid-2" style={{ marginBottom: '24px' }}>
        <div className="card">
          <div className="card-title">
            <span>{city?.name || 'Bengaluru'} Corridor Network Preview</span>
            <button className="btn btn-secondary" onClick={() => onNavigate('map')} style={{ padding: '5px 10px', fontSize: '12px' }}>
              Open Full Map
            </button>
          </div>
          <TrafficMap
            center={city ? [city.latitude, city.longitude] : [12.9716, 77.5946]}
            zoom={city?.zoom || 12}
            roads={roads}
            intersections={liveData?.junctions || []}
          />
          <div style={{ marginTop: '12px', display: 'flex', flexWrap: 'wrap', gap: '12px', fontSize: '11.5px' }}>
            {TRAFFIC_LEGEND.map((item) => (
              <span key={item.key} style={{ display: 'inline-flex', alignItems: 'center', gap: '6px' }}>
                <span style={{ width: '10px', height: '10px', borderRadius: '3px', backgroundColor: item.color }} />
                {item.label}: <strong>{breakdown[item.key] ?? 0}</strong>
              </span>
            ))}
          </div>
        </div>

        <div className="card">
          <div className="card-title">
            <span>Recent Corridor Updates</span>
            <button className="btn btn-secondary" onClick={() => onNavigate('analytics')} style={{ padding: '5px 10px', fontSize: '12px' }}>
              View Analytics
            </button>
          </div>
          {roads.length > 0 ? (
            <div style={{ overflowX: 'auto' }}>
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Road Segment</th>
                    <th>Speed</th>
                    <th>Condition</th>
                    <th>Tag</th>
                  </tr>
                </thead>
                <tbody>
                  {roads.slice(0, 7).map((r) => (
                    <tr key={r.road_id}>
                      <td>
                        <div style={{ fontWeight: 600, color: '#f8fafc', fontSize: '12.5px' }}>{r.road_name}</div>
                        <div style={{ fontSize: '11px', color: '#94a3b8' }}>{r.area_name}</div>
                      </td>
                      <td style={{ fontWeight: 600 }}>
                        {r.current_speed_kmh !== null ? `${r.current_speed_kmh} km/h` : 'Unavailable'}
                      </td>
                      <td>
                        <span className="badge" style={{ backgroundColor: `${r.color_code}22`, color: r.color_code }}>
                          {r.congestion_level}
                        </span>
                      </td>
                      <td style={{ fontSize: '11px', color: '#94a3b8' }}>
                        {r.is_live ? 'Live' : 'Demo'}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div style={{ padding: '32px 16px', textAlign: 'center', color: '#94a3b8', fontSize: '13px' }}>
              No road traffic coverage available for {city?.name}. Select Bengaluru (Phase 1 Pilot) or configure a live provider API key.
            </div>
          )}

          {analytics?.database_record_counts && (
            <div style={{ marginTop: '14px', padding: '10px 12px', background: 'rgba(15,23,42,0.65)', borderRadius: '8px', fontSize: '12px', display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: '8px' }}>
              <span>SQLite Records: <strong>{analytics.database_record_counts.traffic_observations}</strong> obs</span>
              <span><strong>{analytics.database_record_counts.route_recommendations}</strong> routes</span>
              <span><strong>{analytics.database_record_counts.signal_optimizations}</strong> GA runs</span>
            </div>
          )}
        </div>
      </div>

      {/* Quick Access to Six Primary Sections */}
      <div style={{ marginBottom: '10px', fontSize: '13px', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.6px', color: '#94a3b8' }}>
        Six Primary Platform Modules
      </div>
      <div className="grid-3">
        {quickSections.map((sec) => {
          const IconComp = sec.icon;
          return (
            <div
              key={sec.id}
              className="card card-interactive"
              onClick={() => onNavigate(sec.id)}
              style={{ display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}
            >
              <div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '8px' }}>
                  <div style={{ padding: '8px', borderRadius: '8px', backgroundColor: `${sec.color}1f`, color: sec.color }}>
                    <IconComp size={18} />
                  </div>
                  <strong style={{ fontSize: '15px', color: '#ffffff' }}>{sec.title}</strong>
                </div>
                <p style={{ fontSize: '12.5px', color: '#94a3b8' }}>{sec.desc}</p>
              </div>
              <div style={{ marginTop: '12px', display: 'flex', alignItems: 'center', gap: '6px', fontSize: '12px', fontWeight: 600, color: sec.color }}>
                <span>Open Module</span>
                <ArrowRight size={13} />
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
