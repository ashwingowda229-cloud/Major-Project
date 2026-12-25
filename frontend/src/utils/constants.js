/**
 * Smart City Traffic Management Constants & Visual Tokens
 */

export const PROJECT_TITLE = "Machine Learning-Based Traffic Flow Optimization in Smart Cities";
export const PROJECT_SUBTITLE = "Phase 1 Pilot: Bengaluru, Karnataka • India-Wide Expandable ITS";

export const MAP_CENTER = [12.9716, 77.5946]; // Bengaluru, Karnataka
export const MAP_ZOOM = 12;

export const CONGESTION_COLORS = {
  LOW: '#22c55e',         // Green
  MODERATE: '#eab308',    // Yellow
  MEDIUM: '#eab308',      // Yellow alias
  HEAVY: '#f97316',       // Orange
  HIGH: '#f97316',        // Orange alias
  SEVERE: '#ef4444',      // Red
  CRITICAL: '#ef4444',    // Red alias
  UNAVAILABLE: '#9ca3af', // Grey (Traffic information unavailable)
};

export const TRAFFIC_LEGEND = [
  { key: 'LOW', label: 'Low Traffic', color: '#22c55e', desc: 'Speed >= 75% of free-flow' },
  { key: 'MODERATE', label: 'Moderate Traffic', color: '#eab308', desc: '50% - 74% of free-flow' },
  { key: 'HEAVY', label: 'Heavy Traffic', color: '#f97316', desc: '30% - 49% of free-flow' },
  { key: 'SEVERE', label: 'Severe Congestion', color: '#ef4444', desc: 'Speed < 30% of free-flow' },
  { key: 'UNAVAILABLE', label: 'Unavailable', color: '#9ca3af', desc: 'Live data not reported' },
];

export const PRIMARY_SECTIONS = [
  { id: 'overview', label: 'Command Center', group: 'Primary' },
  { id: 'map', label: 'Traffic Map', group: 'Primary' },
  { id: 'search', label: 'Location Search', group: 'Primary' },
  { id: 'routes', label: 'Smart Route Planner', group: 'Primary' },
  { id: 'prediction', label: 'Traffic Prediction', group: 'Primary' },
  { id: 'analytics', label: 'Analytics Dashboard', group: 'Primary' },
  { id: 'optimization', label: 'Signal Optimization', group: 'Primary' },
];

export const ADVANCED_SECTIONS = [
  { id: 'datasets', label: 'Dataset Management', group: 'Advanced Tools' },
  { id: 'preprocess', label: 'Data Preprocessing', group: 'Advanced Tools' },
  { id: 'features', label: 'Feature Engineering', group: 'Advanced Tools' },
  { id: 'prediction_uci', label: 'UCI Volume Predictor', group: 'Advanced Tools' },
  { id: 'classification', label: 'Congestion Classification', group: 'Advanced Tools' },
  { id: 'models', label: 'Model Comparison', group: 'Advanced Tools' },
  { id: 'explainability', label: 'Model Explainability', group: 'Advanced Tools' },
  { id: 'hotspots', label: 'Hotspot Benchmarks', group: 'Advanced Tools' },
  { id: 'coordination', label: 'Corridor Coordination', group: 'Advanced Tools' },
  { id: 'sumo', label: 'SUMO Micro-Simulation', group: 'Advanced Tools' },
  { id: 'evaluation', label: 'Before-&-After Eval', group: 'Advanced Tools' },
  { id: 'weather', label: 'Weather Impact', group: 'Advanced Tools' },
  { id: 'history_pred', label: 'Prediction Logs', group: 'Advanced Tools' },
  { id: 'history_sim', label: 'Simulation Logs', group: 'Advanced Tools' },
  { id: 'reports', label: 'CSV Report Exports', group: 'Advanced Tools' },
  { id: 'about', label: 'About Project', group: 'Advanced Tools' },
];

export const SECTIONS = [...PRIMARY_SECTIONS, ...ADVANCED_SECTIONS];
