import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import { ResponsiveContainer, BarChart, Bar, LineChart, Line, XAxis, YAxis, Tooltip, CartesianGrid, Legend } from 'recharts';
import { CheckCircle, Play, RefreshCw } from 'lucide-react';

export default function BeforeAfterEvaluation() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadBenchmark();
  }, []);

  async function loadBenchmark() {
    setLoading(true);
    try {
      const res = await api.runSimulationBenchmark();
      setData(res.data);
    } catch (err) {
      console.error('Failed to load simulation benchmark:', err);
    } finally {
      setLoading(false);
    }
  }

  const comparisonChartData = data ? [
    {
      metric: 'Avg Waiting Time (s)',
      Baseline: data.baseline_scenario.avg_waiting_time_sec,
      Optimized: data.optimized_scenario.avg_waiting_time_sec,
    },
    {
      metric: 'Avg Queue (veh)',
      Baseline: data.baseline_scenario.avg_queue_length_veh,
      Optimized: data.optimized_scenario.avg_queue_length_veh,
    },
  ] : [];

  return (
    <div className="page-content">
      <div className="page-header">
        <h2 className="page-title">Module 12: Before-and-After Performance Evaluation</h2>
        <p className="page-subtitle">
          Objective comparative evaluation: Fixed-Time Baseline Signal Control vs. Genetic Algorithm Optimized Adaptive Control.
        </p>
      </div>

      <div className="callout callout-info" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <span>
          <strong>Scientific Methodology:</strong> Both scenarios are simulated under identical physical road geometry, identical arrival demand schedules (1,650 vehicles), and identical initial conditions.
        </span>
        <button className="btn btn-secondary" onClick={loadBenchmark} disabled={loading}>
          <RefreshCw size={14} />
          <span>{loading ? 'Simulating...' : 'Re-run Benchmark'}</span>
        </button>
      </div>

      {data && (
        <>
          {/* Top KPI Cards */}
          <div className="grid-4" style={{ marginBottom: '24px' }}>
            <div className="kpi-card">
              <div className="kpi-label">Waiting Time Reduction</div>
              <div className="kpi-value" style={{ color: '#16a34a' }}>
                -{data.percentage_improvements.waiting_time_reduction_percent}%
              </div>
              <div className="kpi-sub">
                From {data.baseline_scenario.avg_waiting_time_sec}s down to {data.optimized_scenario.avg_waiting_time_sec}s/veh
              </div>
            </div>

            <div className="kpi-card">
              <div className="kpi-label">Queue Length Reduction</div>
              <div className="kpi-value" style={{ color: '#2563eb' }}>
                -{data.percentage_improvements.queue_length_reduction_percent}%
              </div>
              <div className="kpi-sub">
                From {data.baseline_scenario.avg_queue_length_veh} down to {data.optimized_scenario.avg_queue_length_veh} vehicles
              </div>
            </div>

            <div className="kpi-card">
              <div className="kpi-label">Vehicle Stops Reduction</div>
              <div className="kpi-value" style={{ color: '#d97706' }}>
                -{data.percentage_improvements.stops_reduction_percent}%
              </div>
              <div className="kpi-sub">
                Total decelerations and halts avoided
              </div>
            </div>

            <div className="kpi-card">
              <div className="kpi-label">Total Vehicles Served</div>
              <div className="kpi-value">
                {data.optimized_scenario.total_vehicles_served}
              </div>
              <div className="kpi-sub">
                Throughput increase: +{data.percentage_improvements.throughput_increase_percent}%
              </div>
            </div>
          </div>

          {/* Table */}
          <div className="card" style={{ marginBottom: '24px' }}>
            <div className="card-title">Comprehensive Before-and-After Performance Metrics Table</div>
            <table className="data-table">
              <thead>
                <tr>
                  <th>Performance Metric</th>
                  <th>Scenario A: Baseline (Fixed-Time)</th>
                  <th>Scenario B: Optimized (Adaptive GA)</th>
                  <th>Calculated Improvement (%)</th>
                  <th>Optimization Goal</th>
                </tr>
              </thead>
              <tbody>
                {data.comparison_metrics_table.map((row, idx) => (
                  <tr key={idx}>
                    <td style={{ fontWeight: 600 }}>{row.metric_name}</td>
                    <td style={{ color: '#dc2626', fontWeight: 600 }}>{row.baseline_value} {row.unit}</td>
                    <td style={{ color: '#16a34a', fontWeight: 700 }}>{row.optimized_value} {row.unit}</td>
                    <td style={{ fontWeight: 700, color: '#2563eb' }}>{row.improvement_percent}</td>
                    <td>
                      <span className="badge badge-low">
                        {row.direction === 'lower_is_better' ? 'Minimize Delay / Queues' : 'Maximize Throughput'}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Chart */}
          <div className="card">
            <div className="card-title">Direct Metric Comparison Bar Chart</div>
            <div style={{ height: '320px', width: '100%' }}>
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={comparisonChartData} margin={{ top: 20, right: 30, left: 20, bottom: 5 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                  <XAxis dataKey="metric" stroke="#64748b" />
                  <YAxis stroke="#64748b" />
                  <Tooltip />
                  <Legend />
                  <Bar dataKey="Baseline" fill="#f43f5e" name="Scenario A: Baseline Fixed-Time" />
                  <Bar dataKey="Optimized" fill="#10b981" name="Scenario B: GA Optimized Adaptive" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
