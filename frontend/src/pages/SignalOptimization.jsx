import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import SignalVisualizer from '../components/SignalVisualizer';
import { ResponsiveContainer, LineChart, Line, XAxis, YAxis, Tooltip, CartesianGrid, Legend } from 'recharts';
import { Play, AlertTriangle, CheckCircle, Sliders } from 'lucide-react';

export default function SignalOptimization() {
  const [intersections, setIntersections] = useState([]);
  const [intersectionId, setIntersectionId] = useState('BLR_SILKBOARD');
  const [cycleLength, setCycleLength] = useState(120);
  const [populationSize, setPopulationSize] = useState(40);
  const [generations, setGenerations] = useState(30);

  const [q1, setQ1] = useState(850);
  const [q2, setQ2] = useState(260);
  const [q3, setQ3] = useState(520);
  const [q4, setQ4] = useState(190);

  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [sumoStatus, setSumoStatus] = useState(null);
  const [history, setHistory] = useState([]);

  useEffect(() => {
    loadInitial();
  }, []);

  async function loadInitial() {
    try {
      const [intRes, sumoRes, histRes] = await Promise.all([
        api.getOptimizableIntersections(),
        api.getSumoStatus(),
        api.getOptimizationHistory(),
      ]);
      setIntersections(intRes.data || []);
      setSumoStatus(sumoRes.data);
      setHistory(histRes.data || []);
    } catch (err) {
      console.error('Failed loading optimization metadata:', err);
    }
  }

  async function handleOptimize(e) {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await api.runSignalOptimization({
        intersection_id: intersectionId,
        cycle_length: parseInt(cycleLength),
        population_size: parseInt(populationSize),
        generations: parseInt(generations),
        demands_vph: [parseFloat(q1), parseFloat(q2), parseFloat(q3), parseFloat(q4)],
        run_simulation: true,
      });
      setResult(res.data);
      const histRes = await api.getOptimizationHistory();
      setHistory(histRes.data || []);
    } catch (err) {
      alert('Optimization failed: ' + (err.response?.data?.detail || err.message));
    } finally {
      setLoading(false);
    }
  }

  const simVal = result?.simulation_validation;

  return (
    <div className="page-content">
      <div className="page-header">
        <div>
          <h2 className="page-title">Signal Optimization & SUMO Validation</h2>
          <p className="page-subtitle">
            Genetic Algorithm 4-phase timing optimization with constraint repair and SUMO/TraCI simulation verification.
          </p>
        </div>
      </div>

      {/* Research Prototype Safety Disclaimer */}
      <div className="callout callout-info">
        <strong>Research Prototype Notice:</strong> Signal recommendations and simulation outputs are advisory only. This platform does not directly control live municipal traffic signal controllers.
      </div>

      {/* SUMO Environment Status Card */}
      {sumoStatus && (
        <div className={`callout ${sumoStatus.is_installed && sumoStatus.network_valid ? 'callout-success' : 'callout-warning'}`}>
          <div style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: '8px' }}>
            <span>
              <strong>SUMO & Network Status:</strong>{' '}
              {sumoStatus.is_installed
                ? 'Eclipse SUMO binary detected.'
                : 'Eclipse SUMO not installed on host — simulation uses explicitly labelled Analytical Queuing Benchmark (NOT native SUMO execution).'}{' '}
              Network XML: {sumoStatus.network_valid ? `Valid (${sumoStatus.network_validation?.connection_count} connections, ${sumoStatus.network_validation?.phase_count} phases)` : 'Invalid'}
            </span>
          </div>
        </div>
      )}

      <div className="grid-2" style={{ marginBottom: '20px' }}>
        {/* Form */}
        <div className="card">
          <div className="card-title">Intersection & Traffic Demand Configuration</div>
          <form onSubmit={handleOptimize}>
            <div className="form-group">
              <label className="form-label">Bengaluru Signalized Intersection</label>
              <select className="form-select" value={intersectionId} onChange={(e) => setIntersectionId(e.target.value)}>
                {intersections.length > 0 ? (
                  intersections.map((node) => (
                    <option key={node.id} value={node.id}>
                      {node.name} ({node.area})
                    </option>
                  ))
                ) : (
                  <option value="BLR_SILKBOARD">Central Silk Board Junction</option>
                )}
              </select>
            </div>

            <div className="grid-3" style={{ gap: '12px' }}>
              <div className="form-group">
                <label className="form-label">Cycle Length (s)</label>
                <input type="number" className="form-input" value={cycleLength} onChange={(e) => setCycleLength(e.target.value)} min="60" max="180" />
              </div>
              <div className="form-group">
                <label className="form-label">GA Population</label>
                <input type="number" className="form-input" value={populationSize} onChange={(e) => setPopulationSize(e.target.value)} min="15" max="100" />
              </div>
              <div className="form-group">
                <label className="form-label">Generations</label>
                <input type="number" className="form-input" value={generations} onChange={(e) => setGenerations(e.target.value)} min="10" max="100" />
              </div>
            </div>

            <div style={{ fontSize: '12px', fontWeight: 600, color: '#94a3b8', marginBottom: '8px' }}>
              Direction-Wise Approach Demand (Vehicles / Hour)
            </div>
            <div className="grid-2" style={{ gap: '12px' }}>
              <div className="form-group">
                <label className="form-label">Phase 1: N-S Through</label>
                <input type="number" className="form-input" value={q1} onChange={(e) => setQ1(e.target.value)} />
              </div>
              <div className="form-group">
                <label className="form-label">Phase 2: N-S Left Turn</label>
                <input type="number" className="form-input" value={q2} onChange={(e) => setQ2(e.target.value)} />
              </div>
              <div className="form-group">
                <label className="form-label">Phase 3: E-W Through</label>
                <input type="number" className="form-input" value={q3} onChange={(e) => setQ3(e.target.value)} />
              </div>
              <div className="form-group">
                <label className="form-label">Phase 4: E-W Left Turn</label>
                <input type="number" className="form-input" value={q4} onChange={(e) => setQ4(e.target.value)} />
              </div>
            </div>

            <button type="submit" className="btn btn-primary" style={{ width: '100%' }} disabled={loading}>
              <Play size={14} />
              <span>{loading ? 'Optimizing & Evaluating...' : 'Run Genetic Algorithm Signal Optimization'}</span>
            </button>
          </form>
        </div>

        {/* Phase Allocation & Simulation Comparison */}
        <div className="card">
          <div className="card-title">Phase Timing Allocation & Delay Evaluation</div>
          {result ? (
            <div>
              <SignalVisualizer
                splits={result.optimized.splits}
                baselineSplits={result.baseline.splits}
                cycleLength={result.parameters.cycle_length_sec}
              />

              <div className="grid-2" style={{ marginTop: '18px', gap: '12px' }}>
                <div style={{ padding: '12px', background: 'rgba(239,68,68,0.12)', borderRadius: '8px', textAlign: 'center' }}>
                  <div style={{ fontSize: '11.5px', color: '#f87171', fontWeight: 600 }}>Baseline Fixed-Time Delay</div>
                  <div style={{ fontSize: '22px', fontWeight: 800, color: '#ffffff' }}>{result.baseline.metrics.avg_delay_sec} s</div>
                  <div style={{ fontSize: '11px', color: '#94a3b8' }}>Queue: {result.baseline.metrics.avg_queue_veh} veh</div>
                </div>
                <div style={{ padding: '12px', background: 'rgba(34,197,94,0.12)', borderRadius: '8px', textAlign: 'center' }}>
                  <div style={{ fontSize: '11.5px', color: '#4ade80', fontWeight: 600 }}>GA-Optimized Delay</div>
                  <div style={{ fontSize: '22px', fontWeight: 800, color: '#4ade80' }}>{result.optimized.metrics.avg_delay_sec} s</div>
                  <div style={{ fontSize: '11px', color: '#bbf7d0' }}>
                    -{result.improvements.delay_reduction_percent}% Delay • -{result.improvements.queue_reduction_percent}% Queue
                  </div>
                </div>
              </div>

              {simVal && (
                <div style={{ marginTop: '14px', padding: '12px', background: 'rgba(15,23,42,0.75)', borderRadius: '8px', fontSize: '12px' }}>
                  <div style={{ fontWeight: 700, color: simVal.sumo_executed ? '#4ade80' : '#facc15', marginBottom: '4px' }}>
                    {simVal.sumo_executed
                      ? 'Verified via Native Eclipse SUMO TraCI'
                      : 'Analytical Validation Result (SUMO Not Executed — Pending SUMO Installation)'}
                  </div>
                  <div style={{ color: '#cbd5e1' }}>
                    Waiting Time: {simVal.baseline_scenario.avg_waiting_time_sec}s → <strong>{simVal.optimized_scenario.avg_waiting_time_sec}s</strong> ({simVal.percentage_improvements.waiting_time_reduction_percent}% reduction) •{' '}
                    Throughput: {simVal.baseline_scenario.total_vehicles_served} → <strong>{simVal.optimized_scenario.total_vehicles_served}</strong> veh/h
                  </div>
                </div>
              )}
            </div>
          ) : (
            <div style={{ height: '280px', display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#94a3b8', fontSize: '13px', textAlign: 'center' }}>
              Select a Bengaluru intersection and click "Run Genetic Algorithm Signal Optimization" to compare baseline and optimized green splits.
            </div>
          )}
        </div>
      </div>

      {/* Convergence + Phase Table */}
      {result && (
        <div className="grid-2" style={{ marginBottom: '20px' }}>
          <div className="card">
            <div className="card-title">GA Delay & Fitness Convergence</div>
            <div style={{ height: '250px', width: '100%' }}>
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={result.convergence_history}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.12)" />
                  <XAxis dataKey="generation" stroke="#94a3b8" fontSize={11} />
                  <YAxis stroke="#94a3b8" fontSize={11} />
                  <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', color: '#f8fafc' }} />
                  <Legend />
                  <Line type="monotone" dataKey="best_delay_sec" stroke="#f87171" strokeWidth={2} dot={false} name="Avg Delay (s)" />
                  <Line type="monotone" dataKey="best_fitness" stroke="#38bdf8" strokeWidth={2} dot={false} name="Fitness Score" />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="card">
            <div className="card-title">Phase-by-Phase Timing Table</div>
            <table className="data-table">
              <thead>
                <tr>
                  <th>Phase</th>
                  <th>Demand</th>
                  <th>Baseline</th>
                  <th>GA Optimized</th>
                </tr>
              </thead>
              <tbody>
                {result.phase_comparison.map((p) => (
                  <tr key={p.phase_index}>
                    <td style={{ fontWeight: 600 }}>{p.phase_name}</td>
                    <td>{p.demand_vph} vph</td>
                    <td>{p.baseline_green_sec}s</td>
                    <td style={{ color: '#38bdf8', fontWeight: 700 }}>{p.optimized_green_sec}s</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Recent Optimization History */}
      <div className="card">
        <div className="card-title">Saved Signal Optimization History (SQLite)</div>
        {history.length > 0 ? (
          <table className="data-table">
            <thead>
              <tr>
                <th>Run ID</th>
                <th>Intersection</th>
                <th>Cycle</th>
                <th>Baseline Delay</th>
                <th>Optimized Delay</th>
                <th>Improvement</th>
                <th>Green Splits</th>
              </tr>
            </thead>
            <tbody>
              {history.slice(0, 8).map((h) => (
                <tr key={h.id}>
                  <td>#{h.id}</td>
                  <td style={{ fontWeight: 600 }}>{h.intersection_id}</td>
                  <td>{h.cycle_length}s</td>
                  <td>{h.baseline_delay_sec}s</td>
                  <td style={{ color: '#4ade80', fontWeight: 600 }}>{h.optimized_delay_sec}s</td>
                  <td style={{ color: '#38bdf8', fontWeight: 700 }}>{h.improvement_percent}%</td>
                  <td style={{ fontFamily: 'monospace', fontSize: '12px' }}>{h.splits ? `[${h.splits.join(', ')}]` : 'N/A'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <div style={{ textAlign: 'center', padding: '20px', color: '#94a3b8', fontSize: '13px' }}>
            No optimization runs stored yet.
          </div>
        )}
      </div>
    </div>
  );
}
