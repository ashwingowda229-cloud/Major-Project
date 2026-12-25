/**
 * Machine Learning-Based Traffic Flow Optimization in Smart Cities
 * Unified Axios API Client (Backend credentials stay strictly server-side).
 */

import axios from 'axios';

const API_BASE = import.meta.env.VITE_API_BASE_URL || '';

const client = axios.create({
  baseURL: API_BASE,
  timeout: 15000,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const api = {
  // System & Multi-City Registry
  getHealth: () => client.get('/api/health'),
  getCities: () => client.get('/api/cities'),

  // Live / Demo Traffic, Area Search & Road Details
  getLiveTraffic: (city = 'bengaluru', refresh = false) =>
    client.get(`/api/traffic/live?city=${encodeURIComponent(city)}&refresh=${refresh}`),
  getAreaTraffic: (q, city = 'bengaluru') =>
    client.get(`/api/traffic/area?q=${encodeURIComponent(q || '')}&city=${encodeURIComponent(city)}`),
  getRoadDetails: (roadId, city = 'bengaluru') =>
    client.get(`/api/traffic/road/${encodeURIComponent(roadId)}?city=${encodeURIComponent(city)}`),
  searchLocations: (q, city = 'bengaluru', limit = 8) =>
    client.get(`/api/traffic/search?q=${encodeURIComponent(q || '')}&city=${encodeURIComponent(city)}&limit=${limit}`),

  // 15/30/60-Min Traffic Forecasting
  getHorizonPredictions: (roadId = null, city = 'bengaluru') => {
    const params = new URLSearchParams({ city });
    if (roadId) params.append('road_id', roadId);
    return client.get(`/api/traffic/predict?${params.toString()}`);
  },

  // Smart Route Recommendation
  getRouteNodes: (city = 'bengaluru') =>
    client.get(`/api/routes/intersections?city=${encodeURIComponent(city)}`),
  getRouteRecommendation: (payload) => client.post('/api/routes/recommend', payload),

  // Analytics Summary & Legacy Trends
  getAnalyticsSummary: (city = 'bengaluru') =>
    client.get(`/api/analytics/summary?city=${encodeURIComponent(city)}`),
  getAnalyticsTrends: () => client.get('/api/analytics/trends'),
  getHotspots: (hour = 17) => client.get(`/api/analytics/hotspots?hour=${hour}`),

  // Signal Optimization & SUMO Validation
  getOptimizableIntersections: () => client.get('/api/optimization/intersections'),
  runSignalOptimization: (payload) => client.post('/api/optimization/signal', payload),
  runOptimization: (payload) => client.post('/api/optimization/run', payload),
  coordinateCorridor: (payload) => client.post('/api/optimization/coordinate-corridor', payload),
  getOptimizationHistory: () => client.get('/api/optimization/history'),

  // SUMO Simulation
  getSumoStatus: () => client.get('/api/simulation/sumo-status'),
  runSimulationBenchmark: () => client.post('/api/simulation/run-benchmark'),
  getSimulationHistory: () => client.get('/api/simulation/history'),

  // Weather (Defaults to selected city / Bengaluru)
  getWeather: (lat = 12.9716, lon = 77.5946) =>
    client.get(`/api/weather/current?lat=${lat}&lon=${lon}`),

  // Intersections (Backward-compat map endpoint)
  getIntersections: () => client.get('/api/intersections/'),
  getLiveMapStatus: (city = 'bengaluru') =>
    client.get(`/api/intersections/live-status?city=${encodeURIComponent(city)}`),

  // Advanced Tools: Datasets, Preprocessing, UCI Historical ML Models
  getDatasets: () => client.get('/api/traffic/datasets'),
  uploadDataset: (formData) =>
    client.post('/api/traffic/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    }),
  triggerPreprocessing: () => client.post('/api/traffic/preprocess'),
  triggerFeatureEngineering: () => client.post('/api/traffic/feature-engineering'),
  predictTraffic: (payload) => client.post('/api/traffic/predict', payload),
  classifyTraffic: (payload) => client.post('/api/traffic/classify', payload),
  getPredictionHistory: () => client.get('/api/traffic/prediction-history'),
  getClassificationHistory: () => client.get('/api/traffic/classification-history'),
  getBenchmarks: () => client.get('/api/models/benchmarks'),
  getFeatureImportance: () => client.get('/api/models/feature-importance'),
  getPredVsActual: () => client.get('/api/models/pred-vs-actual'),

  // Reports
  getDownloadUrl: (reportType) => `${API_BASE}/api/reports/download/${reportType}`,
};

export default api;
