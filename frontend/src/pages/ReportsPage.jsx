import React from 'react';
import { api } from '../services/api';
import { Download, FileText, CheckCircle } from 'lucide-react';

export default function ReportsPage() {
  const reports = [
    {
      type: 'model_benchmarks',
      title: 'Machine Learning Model Benchmarks Report',
      description: 'CSV export containing authentic test-set MAE, RMSE, R² for Linear Regression, Random Forest, and XGBoost models, plus accuracy and F1 scores.',
      filename: 'model_evaluation_benchmarks.csv',
    },
    {
      type: 'predictions',
      title: 'Traffic Volume Prediction History Report',
      description: 'Complete export of all user-executed traffic volume prediction queries, input weather conditions, and model outcomes.',
      filename: 'traffic_predictions_report.csv',
    },
    {
      type: 'optimizations',
      title: 'Genetic Algorithm Signal Optimization Log',
      description: 'Detailed records of evolved 4-phase signal splits, cycle lengths, baseline delays, optimized delays, and percentage improvements.',
      filename: 'genetic_algorithm_optimizations.csv',
    },
    {
      type: 'simulations',
      title: 'SUMO & Analytical Simulation Evaluation Report',
      description: 'Benchmarking outcomes comparing Scenario A (Fixed-Time) vs Scenario B (GA-Optimized) on vehicle throughput, waiting time, and queue lengths.',
      filename: 'simulation_evaluation_runs.csv',
    },
  ];

  return (
    <div className="page-content">
      <div className="page-header">
        <h2 className="page-title">Module 14 (Sub-part): Downloadable Reports & Exports</h2>
        <p className="page-subtitle">
          Export verified experimental metrics, model benchmarks, and optimization logs into CSV files for academic project reports.
        </p>
      </div>

      <div className="grid-2">
        {reports.map((rep) => (
          <div key={rep.type} className="card">
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '8px' }}>
              <FileText size={20} color="#2563eb" />
              <div style={{ fontSize: '15px', fontWeight: 600 }}>{rep.title}</div>
            </div>
            <p style={{ fontSize: '13px', color: '#64748b', marginBottom: '16px' }}>
              {rep.description}
            </p>
            <a
              href={api.getDownloadUrl(rep.type)}
              download={rep.filename}
              className="btn btn-primary"
              style={{ textDecoration: 'none', display: 'inline-flex', width: 'auto' }}
            >
              <Download size={14} />
              <span>Download CSV Report</span>
            </a>
          </div>
        ))}
      </div>
    </div>
  );
}
