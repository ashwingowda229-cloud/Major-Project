import React, { useState } from 'react';
import { api } from '../services/api';
import { Play } from 'lucide-react';

export default function UciVolumePredictor() {
  const [modelName, setModelName] = useState('Random Forest Regressor');
  const [hour, setHour] = useState(17);
  const [dayOfWeek, setDayOfWeek] = useState(2);
  const [month, setMonth] = useState(10);
  const [isHoliday] = useState(0);
  const [tempCelsius, setTempCelsius] = useState(18.0);
  const [rain1h, setRain1h] = useState(0.0);
  const [lag1, setLag1] = useState(3800);

  const [loading, setLoading] = useState(false);
  const [prediction, setPrediction] = useState(null);

  async function handlePredict(e) {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await api.predictTraffic({
        model_name: modelName,
        hour: parseInt(hour),
        day_of_week: parseInt(dayOfWeek),
        month: parseInt(month),
        is_holiday: parseInt(isHoliday),
        temp_celsius: parseFloat(tempCelsius),
        rain_1h: parseFloat(rain1h),
        traffic_lag_1: parseFloat(lag1),
        traffic_lag_2: 3500,
        traffic_lag_24: 3700,
      });
      setPrediction(res.data);
    } catch (err) {
      alert('Prediction failed: ' + (err.response?.data?.detail || err.message));
    } finally {
      setLoading(false);
    }
  }

  const days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];

  return (
    <div className="page-content">
      <div className="page-header">
        <div>
          <h2 className="page-title">Advanced Tools: UCI Metro Volume Predictor (Historical Benchmark)</h2>
          <p className="page-subtitle">
            Preserved hourly volume regression inference trained on the UCI Metro Interstate I-94 dataset (Minnesota). Not validated for Bengaluru roads.
          </p>
        </div>
      </div>

      <div className="grid-2">
        <div className="card">
          <div className="card-title">Prediction Parameters</div>
          <form onSubmit={handlePredict}>
            <div className="form-group">
              <label className="form-label">Trained Regression Model</label>
              <select className="form-select" value={modelName} onChange={(e) => setModelName(e.target.value)}>
                <option value="Random Forest Regressor">Random Forest Regressor (R²: 0.9858, MAE: 147)</option>
                <option value="XGBoost Regressor">XGBoost Regressor (R²: 0.9854, MAE: 152)</option>
                <option value="Linear Regression">Linear Regression Baseline (R²: 0.9374, MAE: 371)</option>
              </select>
            </div>

            <div className="grid-2">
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
            </div>

            <div className="grid-2">
              <div className="form-group">
                <label className="form-label">Temperature: {tempCelsius}°C</label>
                <input type="range" min="-20" max="40" step="1" value={tempCelsius} onChange={(e) => setTempCelsius(e.target.value)} style={{ width: '100%' }} />
              </div>
              <div className="form-group">
                <label className="form-label">Rainfall: {rain1h} mm</label>
                <input type="range" min="0" max="30" step="0.5" value={rain1h} onChange={(e) => setRain1h(e.target.value)} style={{ width: '100%' }} />
              </div>
            </div>

            <div className="form-group">
              <label className="form-label">Traffic Volume at t - 1 (veh/h)</label>
              <input type="number" className="form-input" value={lag1} onChange={(e) => setLag1(e.target.value)} min="0" max="7500" />
            </div>

            <button type="submit" className="btn btn-primary" style={{ width: '100%' }} disabled={loading}>
              <Play size={14} />
              <span>{loading ? 'Executing Inference...' : 'Calculate Predicted Volume'}</span>
            </button>
          </form>
        </div>

        <div className="card">
          <div className="card-title">Inference Output</div>
          {prediction ? (
            <div style={{ textAlign: 'center', padding: '24px 0' }}>
              <div style={{ fontSize: '12px', color: '#94a3b8', textTransform: 'uppercase' }}>Predicted Traffic Volume</div>
              <div style={{ fontSize: '44px', fontWeight: 800, color: '#38bdf8', margin: '8px 0' }}>
                {prediction.predicted_volume.toLocaleString()} <span style={{ fontSize: '15px', color: '#94a3b8' }}>veh/h</span>
              </div>
              <div style={{ fontSize: '12px', color: '#cbd5e1', marginBottom: '12px' }}>Model: {prediction.model_used}</div>
              {prediction.confidence_interval && (
                <div style={{ padding: '10px', background: 'rgba(15,23,42,0.7)', borderRadius: '8px', fontSize: '12.5px' }}>
                  95% CI: [{prediction.confidence_interval.lower_bound_95.toLocaleString()} — {prediction.confidence_interval.upper_bound_95.toLocaleString()} veh/h]
                </div>
              )}
            </div>
          ) : (
            <div style={{ padding: '48px 16px', textAlign: 'center', color: '#94a3b8', fontSize: '13px' }}>
              Run UCI historical model inference on the left.
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
