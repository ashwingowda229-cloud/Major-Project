import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import { ResponsiveContainer, LineChart, Line, XAxis, YAxis, Tooltip, CartesianGrid } from 'recharts';
import { TrendingUp, AlertTriangle, Cloud, RefreshCw } from 'lucide-react';

export default function TrafficPrediction({ selectedCity = 'bengaluru', onNavigate }) {
  const [roads, setRoads] = useState([]);
  const [selectedRoadId, setSelectedRoadId] = useState('');
  const [forecast, setForecast] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    loadForecast(selectedRoadId || null);
  }, [selectedCity]);

  async function loadForecast(roadId = null) {
    setLoading(true);
    setError(null);
    try {
      const [liveRes, predRes] = await Promise.all([
        api.getLiveTraffic(selectedCity),
        api.getHorizonPredictions(roadId, selectedCity),
      ]);
      const availRoads = (liveRes.data.roads || []).filter((r) => r.current_speed_kmh !== null);
      setRoads(availRoads);
      if (!roadId && availRoads.length > 0) {
        setSelectedRoadId(availRoads[0].road_id);
      }
      setForecast(predRes.data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load traffic predictions.');
    } finally {
      setLoading(false);
    }
  }

  const predictions = forecast?.predictions || [];
  const activeItem =
    predictions.find((p) => p.road_id === selectedRoadId) || predictions[0] || null;

  const trendData = activeItem
    ? [
        {
          step: 'Current',
          speed: activeItem.current_observation?.speed_kmh,
          freeFlow: activeItem.current_observation?.free_flow_speed_kmh,
        },
        ...activeItem.horizons.map((h) => ({
          step: `+${h.horizon_minutes} min`,
          speed: h.predicted_speed_kmh,
          freeFlow: activeItem.current_observation?.free_flow_speed_kmh,
        })),
      ]
    : [];

  const uciBench = forecast?.uci_historical_benchmark?.regression_benchmarks || {};

  return (
    <div className="page-content">
      <div className="page-header">
        <div>
          <h2 className="page-title">Traffic Prediction (15 / 30 / 60-Min Horizons) — {forecast?.city?.name || selectedCity}</h2>
          <p className="page-subtitle">
            Short-horizon speed & congestion forecasts separated clearly from current observations and preserved UCI historical benchmarks.
          </p>
        </div>
        <button className="btn btn-secondary" onClick={() => loadForecast(selectedRoadId || null)} disabled={loading}>
          <RefreshCw size={14} />
          <span>Refresh Forecasts</span>
        </button>
      </div>

      {/* Validation Honesty Banner */}
      {forecast && (
        <div className={`callout ${forecast.validated_for_city ? 'callout-success' : 'callout-warning'}`}>
          <div style={{ display: 'flex', alignItems: 'flex-start', gap: '8px' }}>
            <AlertTriangle size={16} style={{ flexShrink: 0, marginTop: '2px' }} />
            <div>
              <strong>
                {forecast.validated_for_city
                  ? 'Validated Bengaluru ML Forecasting Active:'
                  : 'Local Prediction Not Yet Validated on Ground Truth:'}
              </strong>{' '}
              {forecast.validation_summary?.message}
            </div>
          </div>
        </div>
      )}

      {error && <div className="callout callout-warning">{error}</div>}

      {/* Road Selector */}
      {roads.length > 0 && (
        <div className="card" style={{ marginBottom: '20px', padding: '14px 18px' }}>
          <div style={{ display: 'flex', gap: '14px', alignItems: 'center', flexWrap: 'wrap' }}>
            <label className="form-label" style={{ marginBottom: 0 }}>Select Monitored Corridor:</label>
            <select
              className="form-select"
              style={{ maxWidth: '460px' }}
              value={selectedRoadId}
              onChange={(e) => {
                setSelectedRoadId(e.target.value);
                loadForecast(e.target.value);
              }}
            >
              {roads.map((r) => (
                <option key={r.road_id} value={r.road_id}>
                  {r.road_name} ({r.area_name}) — Current: {r.current_speed_kmh} km/h
                </option>
              ))}
            </select>
          </div>
        </div>
      )}

      {loading ? (
        <div className="skeleton" style={{ height: '320px' }} />
      ) : activeItem ? (
        <>
          {/* Current Observed vs 15/30/60m Prediction Cards */}
          <div className="grid-4" style={{ marginBottom: '20px' }}>
            <div className="kpi-card" style={{ borderTop: `3px solid ${activeItem.current_observation?.color_code || '#9ca3af'}` }}>
              <div className="kpi-label">Current Observed / Demo</div>
              <div className="kpi-value">
                {activeItem.current_observation?.speed_kmh !== null
                  ? `${activeItem.current_observation.speed_kmh} km/h`
                  : 'Unavailable'}
              </div>
              <div className="kpi-sub">
                {activeItem.current_observation?.congestion_level} •{' '}
                {activeItem.current_observation?.is_live ? 'Live API' : 'Demo Profile'}
              </div>
            </div>

            {activeItem.horizons.map((h) => (
              <div key={h.horizon_minutes} className="kpi-card" style={{ borderTop: `3px solid ${h.color_code}` }}>
                <div className="kpi-label">Predicted (+{h.horizon_minutes} Min)</div>
                <div className="kpi-value" style={{ color: h.color_code }}>
                  {h.predicted_speed_kmh !== null ? `${h.predicted_speed_kmh} km/h` : 'Unavailable'}
                </div>
                <div className="kpi-sub">
                  {h.predicted_congestion} • {h.target_time_ist}
                </div>
              </div>
            ))}
          </div>

          {/* Trend Chart + Weather & Model Metadata */}
          <div className="grid-2" style={{ marginBottom: '20px' }}>
            <div className="card">
              <div className="card-title">Horizon Speed Trajectory (Current → +60 Min)</div>
              <div style={{ height: '270px', width: '100%' }}>
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={trendData} margin={{ top: 10, right: 20, left: 0, bottom: 10 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.12)" />
                    <XAxis dataKey="step" stroke="#94a3b8" fontSize={12} />
                    <YAxis stroke="#94a3b8" fontSize={12} domain={[0, 'auto']} />
                    <Tooltip
                      contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', color: '#f8fafc' }}
                      formatter={(val) => [`${val} km/h`]}
                    />
                    <Line type="monotone" dataKey="freeFlow" stroke="#64748b" strokeDasharray="5 5" dot={false} name="Free-Flow Speed" />
                    <Line type="monotone" dataKey="speed" stroke="#38bdf8" strokeWidth={3} dot={{ r: 5 }} name="Observed / Forecast Speed" />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="card">
              <div className="card-title">Forecast Model, Weather & Provenance</div>
              <table className="data-table">
                <tbody>
                  <tr>
                    <td>Road Corridor</td>
                    <td style={{ fontWeight: 600 }}>{activeItem.road_name}</td>
                  </tr>
                  <tr>
                    <td>Forecast Method</td>
                    <td style={{ fontSize: '12px' }}>{activeItem.horizons[0]?.model_name}</td>
                  </tr>
                  <tr>
                    <td>Validation Status</td>
                    <td>
                      <span className={`badge ${forecast.validated_for_city ? 'badge-low' : 'badge-moderate'}`}>
                        {forecast.validated_for_city ? 'Validated Bengaluru ML' : 'Unvalidated Baseline'}
                      </span>
                    </td>
                  </tr>
                  <tr>
                    <td>Weather Modifier</td>
                    <td style={{ fontSize: '12px' }}>
                      <Cloud size={12} style={{ verticalAlign: 'middle', marginRight: '4px' }} />
                      {activeItem.weather_context?.condition} ({activeItem.weather_context?.temperature_celsius}°C,{' '}
                      {activeItem.weather_context?.precipitation_mm}mm) • -{activeItem.weather_context?.speed_reduction_percent}% speed factor
                    </td>
                  </tr>
                  <tr>
                    <td>Prediction Timestamp</td>
                    <td style={{ fontSize: '12px' }}>{new Date(forecast.generated_at).toLocaleString()}</td>
                  </tr>
                  <tr>
                    <td>Data Source</td>
                    <td style={{ fontSize: '12px' }}>{forecast.data_source}</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </>
      ) : (
        <div className="card" style={{ textAlign: 'center', padding: '36px', color: '#94a3b8' }}>
          No forecastable corridor observations available for {selectedCity}. Switch to Bengaluru (Phase 1 Pilot) to inspect horizon forecasts.
        </div>
      )}

      {/* Preserved Historical Benchmark Notice */}
      <div className="card">
        <div className="card-title">
          <span>Preserved Historical Benchmark Models (UCI Metro Interstate I-94 — Non-Bengaluru)</span>
          {onNavigate && (
            <button className="btn btn-secondary" onClick={() => onNavigate('prediction_uci')} style={{ fontSize: '12px', padding: '5px 10px' }}>
              Open UCI Volume Simulator
            </button>
          )}
        </div>
        <p style={{ fontSize: '12.5px', color: '#94a3b8', marginBottom: '12px' }}>
          {forecast?.uci_historical_benchmark?.note}
        </p>
        <div className="grid-3">
          {Object.entries(uciBench).map(([name, m]) => (
            <div key={name} style={{ padding: '12px', background: 'rgba(15, 23, 42, 0.6)', borderRadius: '8px' }}>
              <div style={{ fontWeight: 600, fontSize: '13px', color: '#f8fafc', marginBottom: '4px' }}>{name}</div>
              <div style={{ fontSize: '12px', color: '#94a3b8' }}>
                MAE: <strong>{m.mae}</strong> • RMSE: <strong>{m.rmse}</strong> • R²: <strong style={{ color: '#4ade80' }}>{m.r2}</strong>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
