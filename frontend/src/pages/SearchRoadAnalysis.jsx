import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import TrafficMap from '../components/TrafficMap';
import { Search, MapPin, AlertTriangle, Clock, Database } from 'lucide-react';

export default function SearchRoadAnalysis({ selectedCity = 'bengaluru' }) {
  const [query, setQuery] = useState('');
  const [suggestions, setSuggestions] = useState([]);
  const [searching, setSearching] = useState(false);
  const [areaResult, setAreaResult] = useState(null);
  const [selectedRoad, setSelectedRoad] = useState(null);
  const [selectedLoc, setSelectedLoc] = useState(null);
  const [mapCenter, setMapCenter] = useState([12.9716, 77.5946]);
  const [mapZoom, setMapZoom] = useState(12);
  const [noResults, setNoResults] = useState(false);

  useEffect(() => {
    // Load initial verified corridors for quick selection
    runSearch('Outer Ring Road', false);
  }, [selectedCity]);

  async function handleInputChange(val) {
    setQuery(val);
    if (val.trim().length < 2) {
      setSuggestions([]);
      return;
    }
    try {
      const res = await api.searchLocations(val, selectedCity, 7);
      setSuggestions(res.data.results || []);
    } catch {
      setSuggestions([]);
    }
  }

  async function runSearch(searchText, showEmptyWarning = true) {
    const q = (searchText ?? query).trim();
    if (!q) return;
    setSearching(true);
    setNoResults(false);
    setSuggestions([]);
    try {
      const [geoRes, areaRes] = await Promise.all([
        api.searchLocations(q, selectedCity, 8),
        api.getAreaTraffic(q, selectedCity),
      ]);
      const hits = geoRes.data.results || [];
      setAreaResult(areaRes.data);

      if (areaRes.data.roads && areaRes.data.roads.length > 0) {
        const firstRoad = areaRes.data.roads[0];
        setSelectedRoad(firstRoad);
        setMapCenter([firstRoad.midpoint.latitude, firstRoad.midpoint.longitude]);
        setMapZoom(14);
        setSelectedLoc(hits[0] || null);
      } else if (hits.length > 0) {
        setSelectedRoad(null);
        setSelectedLoc(hits[0]);
        setMapCenter([hits[0].latitude, hits[0].longitude]);
        setMapZoom(14);
      } else {
        setSelectedRoad(null);
        setSelectedLoc(null);
        if (showEmptyWarning) setNoResults(true);
      }
    } catch (err) {
      console.error('Location search failed:', err);
      setNoResults(true);
    } finally {
      setSearching(false);
    }
  }

  async function pickSuggestion(item) {
    setQuery(item.name);
    setSuggestions([]);
    setSelectedLoc(item);
    setMapCenter([item.latitude, item.longitude]);
    setMapZoom(14);
    setNoResults(false);
    setSearching(true);
    try {
      if (item.road_id) {
        const [roadRes, areaRes] = await Promise.all([
          api.getRoadDetails(item.road_id, selectedCity),
          api.getAreaTraffic(item.area || item.name, selectedCity),
        ]);
        setSelectedRoad(roadRes.data);
        setAreaResult(areaRes.data);
      } else {
        const areaRes = await api.getAreaTraffic(item.area || item.name, selectedCity);
        setAreaResult(areaRes.data);
        setSelectedRoad(areaRes.data.roads?.[0] || null);
      }
    } catch {
      setSelectedRoad(null);
    } finally {
      setSearching(false);
    }
  }

  const quickQueries = ['Silk Board', 'Outer Ring Road', 'Indiranagar', 'MG Road', 'Hebbal', 'Whitefield', 'Marathahalli', 'Koramangala'];

  return (
    <div className="page-content">
      <div className="page-header">
        <div>
          <h2 className="page-title">Location Search & Road Analysis</h2>
          <p className="page-subtitle">
            Search streets, junctions, areas, and landmarks via geocoding to inspect congestion, speed, and data availability.
          </p>
        </div>
      </div>

      {/* Search Card */}
      <div className="card" style={{ marginBottom: '20px' }}>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            runSearch(query, true);
          }}
          style={{ display: 'flex', gap: '10px', alignItems: 'flex-start', flexWrap: 'wrap' }}
        >
          <div style={{ position: 'relative', flex: '1 1 320px' }}>
            <Search size={16} style={{ position: 'absolute', left: '12px', top: '12px', color: '#64748b' }} />
            <input
              type="text"
              className="form-input"
              placeholder="Search Bengaluru street, junction, or area (e.g., Silk Board, Bellandur, Brigade Road)..."
              value={query}
              onChange={(e) => handleInputChange(e.target.value)}
              style={{ paddingLeft: '38px' }}
            />
            {suggestions.length > 0 && (
              <div className="suggestions-dropdown">
                {suggestions.map((s) => (
                  <div key={s.id} className="suggestion-item" onClick={() => pickSuggestion(s)}>
                    <div style={{ fontWeight: 600, color: '#ffffff' }}>{s.name}</div>
                    <div style={{ fontSize: '11px', color: '#94a3b8' }}>
                      {s.display_name} • {s.source}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
          <button type="submit" className="btn btn-primary" disabled={searching}>
            <Search size={14} />
            <span>{searching ? 'Searching...' : 'Analyze Location'}</span>
          </button>
        </form>

        <div style={{ marginTop: '12px', display: 'flex', flexWrap: 'wrap', gap: '8px', alignItems: 'center' }}>
          <span style={{ fontSize: '11.5px', color: '#94a3b8' }}>Quick searches:</span>
          {quickQueries.map((q) => (
            <button
              key={q}
              type="button"
              className="btn btn-secondary"
              style={{ padding: '4px 10px', fontSize: '11.5px' }}
              onClick={() => {
                setQuery(q);
                runSearch(q, true);
              }}
            >
              {q}
            </button>
          ))}
        </div>
      </div>

      {noResults && (
        <div className="callout callout-warning" style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <AlertTriangle size={16} />
          <span>No matching street, junction, or area found for "{query}" in {selectedCity}.</span>
        </div>
      )}

      {/* Results & Map */}
      <div className="grid-2">
        <div className="card">
          <div className="card-title">Road & Location Traffic Analysis</div>

          {searching ? (
            <div className="skeleton" style={{ height: '320px' }} />
          ) : selectedRoad ? (
            <div>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '12px', gap: '10px' }}>
                <div>
                  <div style={{ fontSize: '17px', fontWeight: 700, color: '#ffffff' }}>{selectedRoad.road_name}</div>
                  <div style={{ fontSize: '12.5px', color: '#94a3b8' }}>{selectedRoad.area_name}</div>
                </div>
                <span
                  className="badge"
                  style={{ backgroundColor: `${selectedRoad.color_code}26`, color: selectedRoad.color_code }}
                >
                  {selectedRoad.congestion_label}
                </span>
              </div>

              <table className="data-table">
                <tbody>
                  <tr>
                    <td>Current Traffic Condition</td>
                    <td style={{ fontWeight: 700, color: selectedRoad.color_code }}>{selectedRoad.congestion_level}</td>
                  </tr>
                  <tr>
                    <td>Average Speed</td>
                    <td style={{ fontWeight: 700 }}>
                      {selectedRoad.current_speed_kmh !== null ? `${selectedRoad.current_speed_kmh} km/h` : 'Unavailable'}
                    </td>
                  </tr>
                  <tr>
                    <td>Traffic Density</td>
                    <td style={{ color: '#94a3b8' }}>Unavailable (Not reported by segment speed API)</td>
                  </tr>
                  <tr>
                    <td>Estimated Travel Time</td>
                    <td>
                      {selectedRoad.travel_time_sec !== null
                        ? `${(selectedRoad.travel_time_sec / 60).toFixed(1)} min (${selectedRoad.distance_m} m)`
                        : 'Unavailable'}
                    </td>
                  </tr>
                  <tr>
                    <td>Last Updated</td>
                    <td style={{ fontSize: '12px' }}>
                      <Clock size={12} style={{ verticalAlign: 'middle', marginRight: '4px' }} />
                      {selectedRoad.observed_at ? new Date(selectedRoad.observed_at).toLocaleString() : 'Unavailable'}
                    </td>
                  </tr>
                  <tr>
                    <td>Data Source</td>
                    <td style={{ fontSize: '12px' }}>
                      <Database size={12} style={{ verticalAlign: 'middle', marginRight: '4px' }} />
                      {selectedRoad.data_source}
                    </td>
                  </tr>
                </tbody>
              </table>

              {areaResult?.roads?.length > 1 && (
                <div style={{ marginTop: '16px' }}>
                  <div style={{ fontSize: '12px', fontWeight: 600, color: '#94a3b8', marginBottom: '8px' }}>
                    Other Matching Area Roads ({areaResult.roads.length})
                  </div>
                  {areaResult.roads.map((r) => (
                    <div
                      key={r.road_id}
                      onClick={() => {
                        setSelectedRoad(r);
                        setMapCenter([r.midpoint.latitude, r.midpoint.longitude]);
                        setMapZoom(14);
                      }}
                      style={{
                        padding: '8px 10px',
                        borderRadius: '6px',
                        marginBottom: '6px',
                        cursor: 'pointer',
                        backgroundColor: selectedRoad.road_id === r.road_id ? 'rgba(56, 189, 248, 0.14)' : 'rgba(15, 23, 42, 0.55)',
                        display: 'flex',
                        justifyContent: 'space-between',
                        fontSize: '12.5px',
                      }}
                    >
                      <span>{r.road_name}</span>
                      <span style={{ color: r.color_code, fontWeight: 600 }}>
                        {r.current_speed_kmh !== null ? `${r.current_speed_kmh} km/h` : 'Unavailable'}
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          ) : selectedLoc ? (
            <div style={{ padding: '16px', background: 'rgba(15, 23, 42, 0.6)', borderRadius: '8px' }}>
              <div style={{ fontSize: '16px', fontWeight: 700, color: '#ffffff', marginBottom: '4px' }}>
                {selectedLoc.name}
              </div>
              <div style={{ fontSize: '12px', color: '#94a3b8', marginBottom: '12px' }}>
                {selectedLoc.display_name} ({selectedLoc.latitude.toFixed(4)}, {selectedLoc.longitude.toFixed(4)})
              </div>
              <div className="callout callout-warning" style={{ marginBottom: 0 }}>
                <strong>Traffic Status: Unavailable</strong> — Geocoded via {selectedLoc.source}, but no monitored road-segment speed sensor is linked to this exact query yet.
              </div>
            </div>
          ) : (
            <div style={{ padding: '40px 16px', textAlign: 'center', color: '#94a3b8', fontSize: '13px' }}>
              Enter a street, junction, or area above to inspect available traffic details.
            </div>
          )}
        </div>

        <div className="card" style={{ padding: '10px' }}>
          <TrafficMap
            center={mapCenter}
            zoom={mapZoom}
            roads={areaResult?.roads || []}
            intersections={
              selectedLoc
                ? [{ id: selectedLoc.id, name: selectedLoc.name, latitude: selectedLoc.latitude, longitude: selectedLoc.longitude, marker_color: '#38bdf8', congestion_level: selectedRoad?.congestion_level || 'UNAVAILABLE' }]
                : []
            }
            selectedRoadId={selectedRoad?.road_id}
            onSelectRoad={(r) => setSelectedRoad(r)}
          />
        </div>
      </div>
    </div>
  );
}
