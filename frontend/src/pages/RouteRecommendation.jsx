import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import TrafficMap from '../components/TrafficMap';
import { Navigation, AlertTriangle, ArrowRight } from 'lucide-react';

export default function RouteRecommendation({ selectedCity = 'bengaluru' }) {
  const [originText, setOriginText] = useState('Central Silk Board Junction');
  const [destText, setDestText] = useState('ITPL / Whitefield Main Rd');
  const [origSuggestions, setOrigSuggestions] = useState([]);
  const [destSuggestions, setDestSuggestions] = useState([]);
  const [origCoords, setOrigCoords] = useState(null);
  const [destCoords, setDestCoords] = useState(null);

  const [result, setResult] = useState(null);
  const [selectedRouteIdx, setSelectedRouteIdx] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    computeRoutes('Central Silk Board Junction', 'ITPL / Whitefield Main Rd');
  }, [selectedCity]);

  async function fetchSuggestions(text, target) {
    if (!text || text.trim().length < 2) {
      target === 'orig' ? setOrigSuggestions([]) : setDestSuggestions([]);
      return;
    }
    try {
      const res = await api.searchLocations(text, selectedCity, 6);
      const list = res.data.results || [];
      target === 'orig' ? setOrigSuggestions(list) : setDestSuggestions(list);
    } catch {
      target === 'orig' ? setOrigSuggestions([]) : setDestSuggestions([]);
    }
  }

  async function computeRoutes(origOverride, destOverride) {
    setLoading(true);
    setError(null);
    setOrigSuggestions([]);
    setDestSuggestions([]);
    try {
      const res = await api.getRouteRecommendation({
        origin: origOverride ?? originText,
        destination: destOverride ?? destText,
        origin_lat: origOverride ? null : origCoords?.lat,
        origin_lon: origOverride ? null : origCoords?.lon,
        dest_lat: destOverride ? null : destCoords?.lat,
        dest_lon: destOverride ? null : destCoords?.lon,
        city: selectedCity,
      });
      setResult(res.data);
      setSelectedRouteIdx(0);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to compute connected route.');
      setResult(null);
    } finally {
      setLoading(false);
    }
  }

  const routes = result?.routes || [];
  const mapCenter = result?.origin
    ? [
        (result.origin.latitude + result.destination.latitude) / 2,
        (result.origin.longitude + result.destination.longitude) / 2,
      ]
    : [12.9716, 77.5946];

  const markers = [];
  if (result?.origin) {
    markers.push({
      id: 'ORIGIN',
      name: `Origin: ${result.origin.resolved_name}`,
      latitude: result.origin.latitude,
      longitude: result.origin.longitude,
      marker_color: '#22c55e',
      congestion_level: 'Origin',
    });
  }
  if (result?.destination) {
    markers.push({
      id: 'DEST',
      name: `Destination: ${result.destination.resolved_name}`,
      latitude: result.destination.latitude,
      longitude: result.destination.longitude,
      marker_color: '#ef4444',
      congestion_level: 'Destination',
    });
  }

  const presets = [
    { label: 'Silk Board → Whitefield', o: 'Central Silk Board Junction', d: 'ITPL / Whitefield Main Rd' },
    { label: 'Hebbal → Koramangala', o: 'Hebbal Flyover Junction', d: 'Koramangala Sony World Junction' },
    { label: 'Majestic → Marathahalli', o: 'Majestic / Kempegowda Junction', d: 'Marathahalli Bridge Junction' },
  ];

  return (
    <div className="page-content">
      <div className="page-header">
        <div>
          <h2 className="page-title">Smart Route Planner — {selectedCity}</h2>
          <p className="page-subtitle">
            Traffic-aware origin-to-destination route recommendation comparing best path and up to two connected alternatives.
          </p>
        </div>
      </div>

      {/* Origin / Destination Planner Card */}
      <div className="card" style={{ marginBottom: '20px' }}>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            computeRoutes();
          }}
        >
          <div className="grid-2" style={{ marginBottom: '12px' }}>
            <div className="form-group" style={{ position: 'relative', marginBottom: 0 }}>
              <label className="form-label">Origin Location (Green Marker)</label>
              <input
                type="text"
                className="form-input"
                value={originText}
                placeholder="Enter starting road, junction, or area..."
                onChange={(e) => {
                  setOriginText(e.target.value);
                  setOrigCoords(null);
                  fetchSuggestions(e.target.value, 'orig');
                }}
              />
              {origSuggestions.length > 0 && (
                <div className="suggestions-dropdown">
                  {origSuggestions.map((s) => (
                    <div
                      key={s.id}
                      className="suggestion-item"
                      onClick={() => {
                        setOriginText(s.name);
                        setOrigCoords({ lat: s.latitude, lon: s.longitude });
                        setOrigSuggestions([]);
                      }}
                    >
                      <div style={{ fontWeight: 600, color: '#fff' }}>{s.name}</div>
                      <div style={{ fontSize: '11px', color: '#94a3b8' }}>{s.display_name}</div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="form-group" style={{ position: 'relative', marginBottom: 0 }}>
              <label className="form-label">Destination Location (Red Marker)</label>
              <input
                type="text"
                className="form-input"
                value={destText}
                placeholder="Enter destination road, junction, or area..."
                onChange={(e) => {
                  setDestText(e.target.value);
                  setDestCoords(null);
                  fetchSuggestions(e.target.value, 'dest');
                }}
              />
              {destSuggestions.length > 0 && (
                <div className="suggestions-dropdown">
                  {destSuggestions.map((s) => (
                    <div
                      key={s.id}
                      className="suggestion-item"
                      onClick={() => {
                        setDestText(s.name);
                        setDestCoords({ lat: s.latitude, lon: s.longitude });
                        setDestSuggestions([]);
                      }}
                    >
                      <div style={{ fontWeight: 600, color: '#fff' }}>{s.name}</div>
                      <div style={{ fontSize: '11px', color: '#94a3b8' }}>{s.display_name}</div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>

          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '10px' }}>
            <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap', alignItems: 'center' }}>
              <span style={{ fontSize: '11.5px', color: '#94a3b8' }}>Presets:</span>
              {presets.map((p) => (
                <button
                  key={p.label}
                  type="button"
                  className="btn btn-secondary"
                  style={{ padding: '5px 10px', fontSize: '11.5px' }}
                  onClick={() => {
                    setOriginText(p.o);
                    setDestText(p.d);
                    setOrigCoords(null);
                    setDestCoords(null);
                    computeRoutes(p.o, p.d);
                  }}
                >
                  {p.label}
                </button>
              ))}
            </div>

            <button type="submit" className="btn btn-primary" disabled={loading}>
              <Navigation size={14} />
              <span>{loading ? 'Finding Optimal Routes...' : 'Find Best & Alternative Routes'}</span>
            </button>
          </div>
        </form>
      </div>

      {error && (
        <div className="callout callout-warning" style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <AlertTriangle size={16} />
          <span>{error}</span>
        </div>
      )}

      {result && (
        <div className={`callout ${result.is_live ? 'callout-success' : 'callout-info'}`}>
          <strong>{result.routing_source}:</strong> {result.recommendation_note}
        </div>
      )}

      <div className="grid-2">
        {/* Route Cards Comparison */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
          {loading ? (
            <div className="skeleton" style={{ height: '320px' }} />
          ) : routes.length > 0 ? (
            routes.map((rt, idx) => {
              const active = idx === selectedRouteIdx;
              return (
                <div
                  key={rt.route_rank}
                  className="card card-interactive"
                  onClick={() => setSelectedRouteIdx(idx)}
                  style={{
                    borderColor: active ? rt.route_color : undefined,
                    borderLeft: `4px solid ${rt.route_color}`,
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                    <div style={{ fontWeight: 700, fontSize: '15px', color: '#ffffff' }}>
                      {rt.label}
                    </div>
                    <span className="badge" style={{ backgroundColor: `${rt.route_color}22`, color: rt.route_color }}>
                      {rt.overall_congestion}
                    </span>
                  </div>

                  <div className="grid-4" style={{ gap: '10px', marginBottom: '10px' }}>
                    <div>
                      <div style={{ fontSize: '11px', color: '#94a3b8' }}>Est. Time</div>
                      <div style={{ fontSize: '18px', fontWeight: 800, color: '#ffffff' }}>{rt.estimated_travel_time_min} min</div>
                    </div>
                    <div>
                      <div style={{ fontSize: '11px', color: '#94a3b8' }}>Distance</div>
                      <div style={{ fontSize: '16px', fontWeight: 700 }}>{rt.distance_km} km</div>
                    </div>
                    <div>
                      <div style={{ fontSize: '11px', color: '#94a3b8' }}>Expected Delay</div>
                      <div style={{ fontSize: '15px', fontWeight: 700, color: rt.expected_delay_min > 3 ? '#fb923c' : '#cbd5e1' }}>
                        {rt.expected_delay_min !== null && rt.expected_delay_min !== undefined ? `+${rt.expected_delay_min} min` : 'Unavailable'}
                      </div>
                    </div>
                    <div>
                      <div style={{ fontSize: '11px', color: '#94a3b8' }}>Avg Speed</div>
                      <div style={{ fontSize: '15px', fontWeight: 700 }}>
                        {rt.avg_speed_kmh ? `${rt.avg_speed_kmh} km/h` : 'Unavailable'}
                      </div>
                    </div>
                  </div>

                  {rt.node_names && (
                    <div style={{ fontSize: '12px', color: '#94a3b8', lineHeight: 1.5 }}>
                      {rt.node_names.map((name, i) => (
                        <React.Fragment key={name}>
                          <span style={{ color: '#cbd5e1' }}>{name}</span>
                          {i < rt.node_names.length - 1 && <ArrowRight size={11} style={{ margin: '0 4px', verticalAlign: 'middle' }} />}
                        </React.Fragment>
                      ))}
                    </div>
                  )}

                  <div style={{ marginTop: '8px', fontSize: '11px', color: '#64748b' }}>
                    Source: {rt.source}
                  </div>
                </div>
              );
            })
          ) : (
            <div className="card" style={{ textAlign: 'center', padding: '36px', color: '#94a3b8' }}>
              No connected routes available for the selected query/city.
            </div>
          )}
        </div>

        {/* Interactive Multi-Route Map */}
        <div className="card" style={{ padding: '10px' }}>
          <div style={{ padding: '6px 8px', fontSize: '12px', color: '#94a3b8', display: 'flex', gap: '16px', flexWrap: 'wrap' }}>
            {routes.map((r) => (
              <span key={r.route_rank} style={{ display: 'inline-flex', alignItems: 'center', gap: '6px' }}>
                <span style={{ width: '16px', height: '4px', backgroundColor: r.route_color, borderRadius: '2px' }} />
                {r.label}
              </span>
            ))}
          </div>
          <TrafficMap
            center={mapCenter}
            zoom={12}
            routes={routes}
            intersections={markers}
          />
        </div>
      </div>
    </div>
  );
}
