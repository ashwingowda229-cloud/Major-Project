import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import { ResponsiveContainer, BarChart, Bar, LineChart, Line, XAxis, YAxis, Tooltip, CartesianGrid, Legend } from 'recharts';

export default function ModelExplainability() {
  const [featureImportances, setFeatureImportances] = useState({ random_forest: [], xgboost: [] });
  const [predVsActual, setPredVsActual] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function fetchData() {
      try {
        const [featRes, predRes] = await Promise.all([
          api.getFeatureImportance(),
          api.getPredVsActual(80),
        ]);
        setFeatureImportances(featRes.data);
        setPredVsActual(predRes.data);
      } catch (err) {
        console.error('Failed to load explainability data:', err);
      } finally {
        setLoading(false);
      }
    }
    fetchData();
  }, []);

  const topFeaturesRF = (featureImportances.random_forest || []).slice(0, 10);

  return (
    <div className="page-content">
      <div className="page-header">
        <h2 className="page-title">Module 5 (Sub-part): Model Explainability & Feature Attribution</h2>
        <p className="page-subtitle">
          Interpreting which features drive traffic predictions and inspecting prediction vs actual curves on held-out test data.
        </p>
      </div>

      <div className="card" style={{ marginBottom: '24px' }}>
        <div className="card-title">Top 10 Feature Importances (Random Forest Regressor)</div>
        <p style={{ fontSize: '13px', color: '#64748b', marginBottom: '16px' }}>
          Calculated via Mean Decrease in Impurity (MDI). Lag-1 (previous hour volume) and Lag-24 (same hour previous day) have the highest predictive power, followed by cyclical hour encodings.
        </p>
        <div style={{ height: '320px', width: '100%' }}>
          <ResponsiveContainer width="100%" height="100%">
            <BarChart layout="vertical" data={topFeaturesRF} margin={{ top: 5, right: 30, left: 100, bottom: 5 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
              <XAxis type="number" fontSize={11} stroke="#64748b" />
              <YAxis type="category" dataKey="feature" fontSize={12} stroke="#334155" width={110} />
              <Tooltip formatter={(val) => [(val * 100).toFixed(2) + '%', 'Relative Importance']} />
              <Bar dataKey="importance" fill="#2563eb" radius={[0, 4, 4, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="card">
        <div className="card-title">Prediction vs Actual Traffic Flow (80 Test-Set Hours)</div>
        <p style={{ fontSize: '13px', color: '#64748b', marginBottom: '16px' }}>
          Chronological tracing of actual ground-truth volume (black dashed) against Random Forest (blue) and XGBoost (red) predictions. Notice the tight tracking of daily morning and evening commuter peaks.
        </p>
        <div style={{ height: '360px', width: '100%' }}>
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={predVsActual} margin={{ top: 10, right: 20, left: 0, bottom: 20 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
              <XAxis dataKey="timestamp" fontSize={11} stroke="#94a3b8" tickFormatter={(t) => t.slice(11, 16)} />
              <YAxis fontSize={11} stroke="#94a3b8" />
              <Tooltip formatter={(val) => [`${val} veh/h`]} />
              <Legend />
              <Line type="monotone" dataKey="actual" stroke="#0f172a" strokeWidth={2} strokeDasharray="4 4" dot={false} name="Actual Ground Truth" />
              <Line type="monotone" dataKey="predicted_rf" stroke="#2563eb" strokeWidth={2} dot={false} name="Random Forest Prediction" />
              <Line type="monotone" dataKey="predicted_xgb" stroke="#dc2626" strokeWidth={1.5} dot={false} name="XGBoost Prediction" />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}
