import React, { useState } from 'react';
import {
  LayoutDashboard,
  Map,
  Search,
  Navigation,
  TrendingUp,
  BarChart2,
  Sliders,
  Database,
  Filter,
  Cpu,
  Tags,
  Layers,
  HelpCircle,
  AlertTriangle,
  PlayCircle,
  CheckCircle,
  Cloud,
  Clock,
  History,
  FileText,
  Info,
  ChevronDown,
  ChevronRight,
  Radio,
} from 'lucide-react';
import { PRIMARY_SECTIONS, ADVANCED_SECTIONS, PROJECT_TITLE, PROJECT_SUBTITLE } from '../utils/constants';

const ICON_MAP = {
  overview: LayoutDashboard,
  map: Map,
  search: Search,
  routes: Navigation,
  prediction: TrendingUp,
  analytics: BarChart2,
  optimization: Sliders,
  datasets: Database,
  preprocess: Filter,
  features: Cpu,
  prediction_uci: TrendingUp,
  classification: Tags,
  models: BarChart2,
  explainability: HelpCircle,
  hotspots: AlertTriangle,
  coordination: Layers,
  sumo: PlayCircle,
  evaluation: CheckCircle,
  weather: Cloud,
  history_pred: Clock,
  history_sim: History,
  reports: FileText,
  about: Info,
};

export default function Sidebar({ activeSection, onSelectSection, isOpen, onClose }) {
  const isAdvancedActive = ADVANCED_SECTIONS.some((s) => s.id === activeSection);
  const [showAdvanced, setShowAdvanced] = useState(isAdvancedActive);

  const handleNav = (id) => {
    onSelectSection(id);
    if (onClose) onClose();
  };

  return (
    <aside className={`sidebar ${isOpen ? 'open' : ''}`}>
      <div className="sidebar-header">
        <span className="project-badge">
          <Radio size={11} />
          <span>Smart City ITS</span>
        </span>
        <div className="sidebar-title">{PROJECT_TITLE}</div>
        <div className="sidebar-subtitle">{PROJECT_SUBTITLE}</div>
      </div>

      <nav className="sidebar-nav">
        <div className="nav-category">Core Platform</div>
        {PRIMARY_SECTIONS.map((item) => {
          const IconComponent = ICON_MAP[item.id] || LayoutDashboard;
          const isActive = activeSection === item.id;
          return (
            <div
              key={item.id}
              className={`nav-item ${isActive ? 'active' : ''}`}
              onClick={() => handleNav(item.id)}
            >
              <IconComponent size={16} />
              <span>{item.label}</span>
            </div>
          );
        })}

        <button
          type="button"
          className="nav-advanced-toggle"
          onClick={() => setShowAdvanced((v) => !v)}
        >
          <span>Advanced Tools ({ADVANCED_SECTIONS.length})</span>
          {showAdvanced ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
        </button>

        {showAdvanced && (
          <div style={{ marginTop: '6px' }}>
            {ADVANCED_SECTIONS.map((item) => {
              const IconComponent = ICON_MAP[item.id] || Cpu;
              const isActive = activeSection === item.id;
              return (
                <div
                  key={item.id}
                  className={`nav-item ${isActive ? 'active' : ''}`}
                  onClick={() => handleNav(item.id)}
                  style={{ fontSize: '12.5px', padding: '7px 12px' }}
                >
                  <IconComponent size={14} />
                  <span>{item.label}</span>
                </div>
              );
            })}
          </div>
        )}
      </nav>
    </aside>
  );
}
