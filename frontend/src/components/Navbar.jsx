import React from 'react';
import { CloudRain, RefreshCw, Menu, Radio, Globe } from 'lucide-react';

export default function Navbar({
  activePageTitle,
  systemOnline,
  isLiveMode,
  cities = [],
  selectedCity = 'bengaluru',
  onSelectCity,
  weather,
  onRefresh,
  onToggleMenu,
}) {
  return (
    <header className="top-navbar">
      <div className="nav-left">
        <button
          type="button"
          className="btn btn-secondary mobile-menu-btn"
          onClick={onToggleMenu}
          style={{ padding: '6px 10px' }}
          title="Toggle Navigation"
        >
          <Menu size={16} />
        </button>
        <div>
          <h1 className="nav-page-title">{activePageTitle}</h1>
        </div>
      </div>

      <div className="nav-actions">
        {/* India City Switcher (Phase 1 Pilot: Bengaluru, Phase 2 Expansion Ready) */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
          <Globe size={14} color="#38bdf8" />
          <select
            aria-label="Select City"
            className="city-selector"
            value={selectedCity}
            onChange={(e) => onSelectCity && onSelectCity(e.target.value)}
          >
            {cities.length > 0 ? (
              cities.map((c) => (
                <option key={c.city_id} value={c.city_id}>
                  {c.name} {c.is_pilot ? '• Phase 1 Pilot' : '• Phase 2 (Unverified)'}
                </option>
              ))
            ) : (
              <option value="bengaluru">Bengaluru • Phase 1 Pilot</option>
            )}
          </select>
        </div>

        {/* Live vs Demonstration Mode Indicator */}
        <div className={`status-pill ${isLiveMode ? 'online' : 'demo'}`} title="Traffic Data Mode">
          <Radio size={12} />
          <span>{isLiveMode ? 'LIVE TRAFFIC API' : 'DEMONSTRATION MODE'}</span>
        </div>

        {weather && (
          <div className="weather-pill">
            <CloudRain size={14} color="#38bdf8" />
            <span>
              {weather.condition} • {weather.temperature_celsius}°C
              {weather.precipitation_mm > 0 && ` (${weather.precipitation_mm}mm)`}
            </span>
          </div>
        )}

        <div className={`status-pill ${systemOnline ? 'online' : 'offline'}`}>
          <span className="status-dot"></span>
          <span>{systemOnline ? 'Backend Online' : 'Backend Offline'}</span>
        </div>

        <button className="btn btn-secondary" onClick={onRefresh} title="Refresh Data" style={{ padding: '6px 10px' }}>
          <RefreshCw size={14} />
        </button>
      </div>
    </header>
  );
}
