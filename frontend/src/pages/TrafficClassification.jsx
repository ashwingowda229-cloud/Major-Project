import React, { useState } from 'react';
import { api } from '../services/api';
import { Tags, Play } from 'lucide-react';

export default function TrafficClassification() {
  const [modelName, setModelName] = useState('Random Forest Classifier');
  const [hour, setHour] = useState(17);
  const [dayOfWeek, setDayOfWeek] = useState(2);
  const [tempCelsius, setTempCelsius] = useState(18.0);
  const [rain1h, setRain1h] = useState(0.0);
  const [lag1, setLag1] = useState(4800);

  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);

  async function handleClassify(e) {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await api.classifyTraffic({
        model_name: modelName,
        hour: parseInt(hour),
        day_of_week: parseInt(dayOfWeek),
        month: 10,
        temp_celsius: parseFloat(tempCelsius),
        rain_1h: parseFloat(rain1h),
        traffic_lag_1: parseFloat(lag1),
      });
      setResult(res.data);
    } catch (err) {
      alert('Classification failed: ' + (err.response?.data?.detail || err.message));
    } finally {
      setLoading(false);
    }
  }

  const days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];

  const getBadgeClass = (category) => {
    if (category === 'Low Traffic') return 'badge-low';
    if (category === 'Medium Traffic') return 'badge-medium';
    return 'badge-high';
  };

  return (
    <div className="page-content">
      <div className="page-header">
        <h2 className="page-title">Module 4: Traffic Congestion Classification</h2>
        <p className="page-subtitle">
          Classifies traffic flow conditions into exactly 3 discrete Level-of-Service tiers: Low, Medium, or High Traffic.
        </p>
      </div>

      <div className="callout callout-warning">
        <strong>Transportation Engineering Note:</strong> These three categories are relative classifications derived directly from training set volume quantiles (Tertiles: 33.3% and 66.7%). They indicate relative capacity utilization along the highway corridor.
      </div>

      <div className="grid-2">
        <div className="card">
          <div className="card-title">Classification Input Parameters</div>
          <form onSubmit={handleClassify}>
            <div className="form-group">
              <label className="form-label">Classification Algorithm</label>
              <select className="form-select" value={modelName} onChange={(e) => setModelName(e.target.value)}>
                <option value="Random Forest Classifier">Random Forest Classifier (Accuracy: 94.53%, F1: 0.9452)</option>
                <option value="XGBoost Classifier">XGBoost Classifier (Accuracy: 94.48%, F1: 0.9446)</option>
              </select>
            </div>

            <div className="form-group">
              <label className="form-label">Hour of Day: {hour}:00</label>
              <input type="range" min="0" max="23" value={hour} onChange={(e) => setHour(e.target.value)} style={{ width: '100%' }} />
            </div>

            <div className="form-group">
              <label className="form-label">Day of Week</label>
              <select className="form-select" value={dayOfWeek} onChange={(e) => setDayOfWeek(e.target.value)}>
                {days.map((d, idx) => (
                  <option key={idx} value={idx}>{d}</option>
                ))}
              </select>
            </div>

            <div className="form-group">
              <label className="form-label">Volume at t - 1 (veh/h)</label>
              <input type="number" className="form-input" value={lag1} onChange={(e) => setLag1(e.target.value)} min="0" max="7500" />
            </div>

            <button type="submit" className="btn btn-primary" style={{ width: '100%' }} disabled={loading}>
              <Play size={14} />
              <span>{loading ? 'Evaluating Classifier...' : 'Classify Congestion Tier'}</span>
            </button>
          </form>
        </div>

        <div>
          {result ? (
            <div className="card">
              <div className="card-title">Predicted Congestion Tier</div>
              <div style={{ textAlign: 'center', padding: '24px 0' }}>
                <span className={`badge ${getBadgeClass(result.predicted_category)}`} style={{ fontSize: '18px', padding: '8px 20px', borderRadius: '30px' }}>
                  {result.predicted_category}
                </span>
                <div style={{ fontSize: '13px', color: '#64748b', marginTop: '12px' }}>
                  Model: {result.model_used}
                </div>
              </div>

              {/* Class Probability Distribution */}
              <div style={{ marginBottom: '16px' }}>
                <div style={{ fontSize: '12px', fontWeight: 600, color: '#475569', marginBottom: '8px' }}>
                  Posterior Probability Distribution:
                </div>
                {Object.entries(result.class_probabilities).map(([cat, prob]) => (
                  <div key={cat} style={{ marginBottom: '8px' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12px', marginBottom: '2px' }}>
                      <span>{cat}</span>
                      <span style={{ fontWeight: 600 }}>{(prob * 100).toFixed(1)}%</span>
                    </div>
                    <div style={{ height: '8px', backgroundColor: '#e2e8f0', borderRadius: '4px', overflow: 'hidden' }}>
                      <div style={{ height: '100%', width: `${prob * 100}%`, backgroundColor: cat === 'Low Traffic' ? '#22c55e' : cat === 'Medium Traffic' ? '#eab308' : '#ef4444' }} />
                    </div>
                  </div>
                ))}
              </div>

              <div style={{ padding: '10px 12px', backgroundColor: '#f8fafc', borderRadius: '6px', fontSize: '12px', color: '#64748b' }}>
                {result.threshold_explanation}
              </div>
            </div>
          ) : (
            <div className="card" style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100%', minHeight: '260px', color: '#94a3b8' }}>
              Select parameters and click "Classify Congestion Tier" to see category probabilities.
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
