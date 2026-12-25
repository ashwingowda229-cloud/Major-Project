import React, { useState } from 'react';
import { api } from '../services/api';
import { Filter, CheckCircle, AlertTriangle, Play } from 'lucide-react';

export default function DataPreprocessing() {
  const [running, setRunning] = useState(false);
  const [result, setResult] = useState(null);

  async function handleRun() {
    setRunning(true);
    setResult(null);
    try {
      const res = await api.triggerPreprocessing();
      setResult(res.data);
    } catch (err) {
      alert('Preprocessing failed: ' + (err.response?.data?.detail || err.message));
    } finally {
      setRunning(false);
    }
  }

  return (
    <div className="page-content">
      <div className="page-header">
        <h2 className="page-title">Module 1: Data Preprocessing Pipeline</h2>
        <p className="page-subtitle">
          Detects and cleans raw sensor errors, imputes physical impossibilities, and consolidates chronological timestamps.
        </p>
      </div>

      <div className="grid-2" style={{ marginBottom: '24px' }}>
        <div className="card">
          <div className="card-title">Documented Outlier Cleaning Logic</div>
          <table className="data-table">
            <thead>
              <tr>
                <th>Anomaly Type</th>
                <th>Raw Value</th>
                <th>Cleaned Treatment</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td style={{ fontWeight: 600 }}>Zero Kelvin Sensor Faults</td>
                <td>temp = 0.0 K (-273.15°C)</td>
                <td>Replaced 10 abnormal readings with seasonal median (282.45 K). Converted to Celsius.</td>
              </tr>
              <tr>
                <td style={{ fontWeight: 600 }}>Rain Sensor Glitch Outliers</td>
                <td>rain_1h = 9831.3 mm/h</td>
                <td>Capped extreme precipitation values (&gt;100mm/h) to 0.0 to prevent gradient explosion.</td>
              </tr>
              <tr>
                <td style={{ fontWeight: 600 }}>Missing Holiday Flags</td>
                <td>holiday = NaN</td>
                <td>Imputed missing values with 'None' and created binary 'is_holiday' indicator.</td>
              </tr>
              <tr>
                <td style={{ fontWeight: 600 }}>Hourly Duplicate Logs</td>
                <td>7,629 duplicate hours</td>
                <td>Grouped by hourly timestamp; averaged numerical readings and preserved primary weather mode.</td>
              </tr>
            </tbody>
          </table>
        </div>

        <div className="card">
          <div className="card-title">Execute Preprocessing Pipeline</div>
          <p style={{ fontSize: '13px', color: '#64748b', marginBottom: '16px' }}>
            Consolidates the 48,204 raw records of the UCI Metro Interstate Traffic Volume dataset into 40,575 clean, deduplicated, chronologically continuous hourly records.
          </p>
          <button className="btn btn-primary" onClick={handleRun} disabled={running}>
            <Play size={14} />
            <span>{running ? 'Processing Clean Dataset...' : 'Run Preprocessing Pipeline'}</span>
          </button>

          {result && (
            <div style={{ marginTop: '16px', padding: '12px', backgroundColor: '#f0fdf4', borderRadius: '6px', border: '1px solid #bbf7d0' }}>
              <div style={{ color: '#166534', fontWeight: 600, fontSize: '14px', marginBottom: '4px' }}>
                ✓ {result.message}
              </div>
              <div style={{ fontSize: '12px', color: '#334155' }}>
                Records consolidated: <strong>{result.records_processed.toLocaleString()}</strong> rows.
              </div>
              <div style={{ fontSize: '12px', color: '#334155' }}>
                Chronological range: {result.date_range.start} to {result.date_range.end}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
