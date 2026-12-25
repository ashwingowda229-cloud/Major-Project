import React, { useState, useEffect } from 'react';
import Navbar from './components/Navbar';
import Sidebar from './components/Sidebar';
import { api } from './services/api';
import { SECTIONS } from './utils/constants';

// Core Smart City Sections & Overview
import OverviewDashboard from './pages/OverviewDashboard';
import InteractiveMapPage from './pages/InteractiveMapPage';
import SearchRoadAnalysis from './pages/SearchRoadAnalysis';
import RouteRecommendation from './pages/RouteRecommendation';
import TrafficPrediction from './pages/TrafficPrediction';
import TrafficAnalytics from './pages/TrafficAnalytics';
import SignalOptimization from './pages/SignalOptimization';

// Preserved Advanced Tools & Academic Benchmark Pages
import DatasetManagement from './pages/DatasetManagement';
import DataPreprocessing from './pages/DataPreprocessing';
import FeatureEngineering from './pages/FeatureEngineering';
import UciVolumePredictor from './pages/UciVolumePredictor';
import TrafficClassification from './pages/TrafficClassification';
import ModelComparison from './pages/ModelComparison';
import ModelExplainability from './pages/ModelExplainability';
import CongestionHotspots from './pages/CongestionHotspots';
import MultiIntersectionCoordination from './pages/MultiIntersectionCoordination';
import SumoSimulation from './pages/SumoSimulation';
import BeforeAfterEvaluation from './pages/BeforeAfterEvaluation';
import WeatherIntegration from './pages/WeatherIntegration';
import PredictionHistoryPage from './pages/PredictionHistoryPage';
import SimulationHistoryPage from './pages/SimulationHistoryPage';
import ReportsPage from './pages/ReportsPage';
import AboutProject from './pages/AboutProject';

export default function App() {
  const [activeSection, setActiveSection] = useState('overview');
  const [selectedCity, setSelectedCity] = useState('bengaluru');
  const [cities, setCities] = useState([]);
  const [systemOnline, setSystemOnline] = useState(true);
  const [isLiveMode, setIsLiveMode] = useState(false);
  const [weather, setWeather] = useState(null);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  useEffect(() => {
    loadGlobalStatus(selectedCity);
  }, [selectedCity]);

  async function loadGlobalStatus(cityId) {
    try {
      const [hRes, cRes, liveRes] = await Promise.all([
        api.getHealth(),
        api.getCities(),
        api.getLiveTraffic(cityId),
      ]);
      setSystemOnline(hRes.data.status === 'healthy');
      const cityList = cRes.data.cities || [];
      setCities(cityList);
      setIsLiveMode(Boolean(liveRes.data?.is_live));

      const cityObj = cityList.find((c) => c.city_id === cityId);
      const lat = cityObj?.latitude ?? 12.9716;
      const lon = cityObj?.longitude ?? 77.5946;
      const wRes = await api.getWeather(lat, lon);
      setWeather(wRes.data);
    } catch (err) {
      setSystemOnline(false);
    }
  }

  const activePageObj = SECTIONS.find((s) => s.id === activeSection) || SECTIONS[0];

  const renderActivePage = () => {
    switch (activeSection) {
      case 'overview':
        return <OverviewDashboard selectedCity={selectedCity} onNavigate={setActiveSection} />;
      case 'map':
        return <InteractiveMapPage selectedCity={selectedCity} />;
      case 'search':
        return <SearchRoadAnalysis selectedCity={selectedCity} />;
      case 'routes':
        return <RouteRecommendation selectedCity={selectedCity} />;
      case 'prediction':
        return <TrafficPrediction selectedCity={selectedCity} onNavigate={setActiveSection} />;
      case 'analytics':
        return <TrafficAnalytics selectedCity={selectedCity} />;
      case 'optimization':
        return <SignalOptimization />;

      // Preserved Advanced Tools
      case 'datasets':
        return <DatasetManagement />;
      case 'preprocess':
        return <DataPreprocessing />;
      case 'features':
        return <FeatureEngineering />;
      case 'prediction_uci':
        return <UciVolumePredictor />;
      case 'classification':
        return <TrafficClassification />;
      case 'models':
        return <ModelComparison />;
      case 'explainability':
        return <ModelExplainability />;
      case 'hotspots':
        return <CongestionHotspots />;
      case 'coordination':
        return <MultiIntersectionCoordination />;
      case 'sumo':
        return <SumoSimulation onNavigate={setActiveSection} />;
      case 'evaluation':
        return <BeforeAfterEvaluation />;
      case 'weather':
        return <WeatherIntegration />;
      case 'history_pred':
        return <PredictionHistoryPage />;
      case 'history_sim':
        return <SimulationHistoryPage />;
      case 'reports':
        return <ReportsPage />;
      case 'about':
        return <AboutProject />;
      default:
        return <OverviewDashboard selectedCity={selectedCity} onNavigate={setActiveSection} />;
    }
  };

  return (
    <div className="app-container">
      <Sidebar
        activeSection={activeSection}
        onSelectSection={setActiveSection}
        isOpen={mobileMenuOpen}
        onClose={() => setMobileMenuOpen(false)}
      />
      <div className="main-wrapper">
        <Navbar
          activePageTitle={activePageObj.label}
          systemOnline={systemOnline}
          isLiveMode={isLiveMode}
          cities={cities}
          selectedCity={selectedCity}
          onSelectCity={setSelectedCity}
          weather={weather}
          onRefresh={() => loadGlobalStatus(selectedCity)}
          onToggleMenu={() => setMobileMenuOpen((v) => !v)}
        />
        {renderActivePage()}
      </div>
    </div>
  );
}
