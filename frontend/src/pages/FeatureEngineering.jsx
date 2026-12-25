import React, { useState } from 'react';
import { api } from '../services/api';
import { Cpu, Play, CheckCircle } from 'lucide-react';

export default function FeatureEngineering() {
  const [running, setRunning] = useState(false);
  const [result, setResult] = useState(null);

  async function handleRun() {
    setRunning(true);
    setResult(null);
    try {
      const res = await api.triggerFeatureEngineering();
      setResult(res.data);
    } catch (err) {
      alert('Feature engineering failed: ' + (err.response?.data?.detail || err.message));
    } finally {
      setRunning(false);
    }
  }

  const featureCategories = [
    {
      category: 'Temporal Features',
      description: 'Captures daily, weekly, and seasonal commuter rhythms.',
      features: ['hour', 'day_of_week', 'month', 'is_weekend', 'is_peak_hour', 'is_holiday'],
    },
    {
      category: 'Cyclical Transforms',
      description: 'Smooth continuous representation of cyclical time without artificial boundary discontinuities at midnight.',
      features: ['hour_sin', 'hour_cos', 'day_sin', 'day_cos', 'month_sin', 'month_cos'],
    },
    {
      category: 'Historical Lag Features',
      description: 'Captures short-term traffic momentum strictly using preceding historical time steps (t-1, t-2, t-24) to prevent lookahead leakage.',
      features: ['traffic_lag_1', 'traffic_lag_2', 'traffic_lag_24'],
    },
    {
      category: 'Rolling Statistical Windows',
      description: 'Moving average volume trends over preceding 3-hour, 6-hour, and 24-hour windows.',
      features: ['rolling_mean_3h', 'rolling_mean_6h', 'rolling_mean_24h'],
    },
    {
      category: 'Environmental Factors',
      description: 'Impact of rain, snow, temperature, and cloudiness on vehicle flow rate and speeds.',
      features: ['temp_celsius', 'rain_1h', 'snow_1h', 'clouds_all'],
    },
  ];

  return (
    <div className="page-content">
      <div className="page-header">
        <h2 className="page-title">Module 2: Feature Engineering Pipeline</h2>
        <p className="page-subtitle">
          Constructs 24 machine learning features derived strictly from chronological observations, preventing future data leakage.
        </p>
      </div>

      <div className="callout callout-info">
        <strong>Anti-Leakage Guarantee:</strong> Lag and rolling features are shifted by 1 full step ($t-1$), ensuring the model only evaluates historical information during training and inference.
      </div>

      <div className="card" style={{ marginBottom: '24px' }}>
        <div className="card-title">
          <span>Engineered Feature Taxonomy</span>
          <button className="btn btn-primary" onClick={handleRun} disabled={running}>
            <Play size={14} />
            <span>{running ? 'Engineering Features...' : 'Re-run Feature Pipeline'}</span>
          </button>
        </div>

        {result && (
          <div style={{ marginBottom: '16px', padding: '12px', backgroundColor: '#f0fdf4', borderRadius: '6px', border: '1px solid #bbf7d0' }}>
            <span style={{ color: '#166534', fontWeight: 600 }}>✓ {result.message}</span> ({result.features_created} features across {result.total_records.toLocaleString()} records).
          </div>
        )}

        <table className="data-table">
          <thead>
            <tr>
              <th>Feature Group</th>
              <th>Description & Engineering Rationale</th>
              <th>Generated Column Names</th>
            </tr>
          </thead>
          <tbody>
            {featureCategories.map((f, idx) => (
              <tr key={idx}>
                <td style={{ fontWeight: 600 }}>{f.category}</td>
                <td style={{ fontSize: '13px', color: '#475569' }}>{f.description}</td>
                <td>
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: '4px' }}>
                    {f.features.map((feat) => (
                      <span key={feat} style={{ backgroundColor: '#f1f5f9', color: '#0f172a', padding: '2px 6px', borderRadius: '4px', fontSize: '11px', fontFamily: 'monospace' }}>
                        {feat}
                      </span>
                    ))}
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
