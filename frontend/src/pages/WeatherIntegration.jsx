import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import { Cloud, CloudRain, Wind, Thermometer, AlertCircle, RefreshCw } from 'lucide-react';

export default function WeatherIntegration() {
  const [weather, setWeather] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchWeather();
  }, []);

  async function fetchWeather() {
    setLoading(true);
    try {
      const res = await api.getWeather();
      setWeather(res.data);
    } catch (err) {
      console.error('Failed to load weather data:', err);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="page-content">
      <div className="page-header">
        <h2 className="page-title">Module 8: Environmental & Weather Integration</h2>
        <p className="page-subtitle">
          Real-time weather parameters queried from Open-Meteo API and calculated traffic impact factors.
        </p>
      </div>

      <div className="callout callout-info" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <span>
          <strong>Open-Meteo Integration:</strong> Keyless weather API queried for Bengaluru, Karnataka (Latitude 12.9716°, Longitude 77.5946°). When offline, an explicit fallback engine reports fallback status.
        </span>
        <button className="btn btn-secondary" onClick={fetchWeather}>
          <RefreshCw size={14} />
          <span>Refresh Weather</span>
        </button>
      </div>

      {weather && (
        <>
          <div className="grid-4" style={{ marginBottom: '24px' }}>
            <div className="kpi-card">
              <div className="kpi-label">Current Condition</div>
              <div className="kpi-value" style={{ fontSize: '20px', color: '#2563eb' }}>{weather.condition}</div>
              <div className="kpi-sub">Source: {weather.source}</div>
            </div>

            <div className="kpi-card">
              <div className="kpi-label">Temperature</div>
              <div className="kpi-value">{weather.temperature_celsius}°C</div>
              <div className="kpi-sub">Humidity: {weather.humidity_percent}%</div>
            </div>

            <div className="kpi-card">
              <div className="kpi-label">Precipitation</div>
              <div className="kpi-value">{weather.precipitation_mm} mm</div>
              <div className="kpi-sub">Hourly rainfall</div>
            </div>

            <div className="kpi-card">
              <div className="kpi-label">Wind Speed</div>
              <div className="kpi-value">{weather.wind_speed_kmh} km/h</div>
              <div className="kpi-sub">Surface wind speed</div>
            </div>
          </div>

          <div className="card">
            <div className="card-title">Impact on Road Network Operations (FHWA Guideline Formulation)</div>
            <div className="grid-2" style={{ marginTop: '16px' }}>
              <div style={{ padding: '16px', backgroundColor: '#f8fafc', borderRadius: '8px' }}>
                <div style={{ fontSize: '13px', fontWeight: 600, color: '#475569', marginBottom: '8px' }}>
                  Capacity & Speed Degradation Factors
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '8px', fontSize: '14px' }}>
                  <span>Roadway Capacity Reduction:</span>
                  <strong style={{ color: weather.traffic_impact.capacity_reduction_percent > 0 ? '#dc2626' : '#16a34a' }}>
                    -{weather.traffic_impact.capacity_reduction_percent}%
                  </strong>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '14px' }}>
                  <span>Free-Flow Speed Reduction:</span>
                  <strong style={{ color: weather.traffic_impact.speed_reduction_percent > 0 ? '#dc2626' : '#16a34a' }}>
                    -{weather.traffic_impact.speed_reduction_percent}%
                  </strong>
                </div>
              </div>

              <div style={{ padding: '16px', backgroundColor: '#eff6ff', borderRadius: '8px', borderLeft: '4px solid #3b82f6' }}>
                <div style={{ fontSize: '13px', fontWeight: 600, color: '#1e40af', marginBottom: '6px' }}>
                  Active Operational Advisory
                </div>
                <p style={{ fontSize: '13px', color: '#1e3a8a' }}>
                  {weather.traffic_impact.safety_advisory}
                </p>
                <div style={{ marginTop: '12px', fontSize: '11px', color: '#64748b' }}>
                  Last API update: {weather.timestamp}
                </div>
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
