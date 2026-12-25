import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import TrafficMap from '../components/TrafficMap';
import { TRAFFIC_LEGEND } from '../utils/constants';
import { RefreshCw, Search, Clock, Database, MapPin } from 'lucide-react';

export default function InteractiveMapPage({ selectedCity = 'bengaluru' }) {
  const [liveData, setLiveData] = useState(null);
  const [selectedRoad, setSelectedRoad] = useState(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [mapCenter, setMapCenter] = useState([12.9716, 77.5946]);
  const [mapZoom, setMapZoom] = useState(12);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    fetchTraffic(false);
  }, [selectedCity]);

  async function fetchTraffic(forceRefresh = false) {
    setLoading(true);
    setError(null);
    try {
      const res = await api.getLiveTraffic(selectedCity, forceRefresh);
      setLiveData(res.data);
      const city = res.data.city;
      if (city) {
        setMapCenter([city.latitude, city.longitude]);
        setMapZoom(city.zoom || 12);
      }
      const firstAvail = (res.data.roads || []).find((r) => r.current_speed_kmh !== null) || (res.data.roads || [])[0] || null;
      setSelectedRoad(firstAvail);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load traffic map data.');
    } finally {
      setLoading(false);
    }
  }

  const allRoads = liveData?.roads || [];
  const filteredRoads = searchQuery.trim()
    ? allRoads.filter(
        (r) =>
          r.road_name.toLowerCase().includes(searchQuery.toLowerCase()) ||
          r.area_name.toLowerCase().includes(searchQuery.toLowerCase())
      )
    : allRoads;

  const handleSelectRoad = (road) => {
    setSelectedRoad(road);
    if (road?.midpoint) {
      setMapCenter([road.midpoint.latitude, road.midpoint.longitude]);
      setMapZoom(14);
    }
  };

  return (
    <div className="page-content">
      <div className="page-header">
        <div>
          <h2 className="page-title">Traffic Map — {liveData?.city?.name || selectedCity}</h2>
          <p className="page-subtitle">
            Interactive corridor map color-coded by observed speed ratio. Click any road segment to inspect traffic details.
          </p>
        </div>
        <div style={{ display: 'flex', gap: '10px', alignItems: 'center' }}>
          <button
            className="btn btn-secondary"
            onClick={() => {
              if (liveData?.city) {
                setMapCenter([liveData.city.latitude, liveData.city.longitude]);
                setMapZoom(liveData.city.zoom || 12);
              }
            }}
          >
            <MapPin size={14} />
            <span>Reset View</span>
          </button>
          <button className="btn btn-primary" onClick={() => fetchTraffic(true)} disabled={loading}>
            <RefreshCw size={14} />
            <span>{loading ? 'Refreshing...' : 'Refresh Traffic'}</span>
          </button>
        </div>
      </div>

      {/* Live vs Demo Banner */}
      {liveData && (
        <div className={`callout ${liveData.is_live ? 'callout-success' : 'callout-warning'}`}>
          <div style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: '8px' }}>
            <span>
              <strong>{liveData.is_live ? 'LIVE DATA SOURCE:' : 'DEMONSTRATION MODE:'}</strong> {liveData.data_source} —{' '}
              {liveData.coverage_message}
            </span>
            <span style={{ fontSize: '12px', display: 'inline-flex', alignItems: 'center', gap: '5px' }}>
              <Clock size={12} />
              Updated: {new Date(liveData.last_updated).toLocaleString()}
            </span>
          </div>
        </div>
      )}

      {error && <div className="callout callout-warning">{error}</div>}

      {/* Filter Bar */}
      <div className="card" style={{ marginBottom: '20px', padding: '14px 18px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px', flexWrap: 'wrap' }}>
          <div style={{ position: 'relative', flex: '1 1 280px' }}>
            <Search size={15} style={{ position: 'absolute', left: '12px', top: '11px', color: '#64748b' }} />
            <input
              type="text"
              className="form-input"
              placeholder="Filter visible roads by name or area (e.g., Outer Ring Road, Silk Board, Indiranagar)..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              style={{ paddingLeft: '36px' }}
            />
          </div>
          <div style={{ fontSize: '12.5px', color: '#94a3b8' }}>
            Showing <strong>{filteredRoads.length}</strong> of {allRoads.length} road corridors
          </div>
        </div>
      </div>

      {/* Map + Selected Road Inspector */}
      <div style={{ display: 'grid', gridTemplateColumns: 'minmax(0, 2.2fr) minmax(300px, 1fr)', gap: '20px', marginBottom: '20px' }}>
        <div className="card" style={{ padding: '10px' }}>
          {loading && !liveData ? (
            <div className="skeleton" style={{ height: '500px' }} />
          ) : (
            <TrafficMap
              center={mapCenter}
              zoom={mapZoom}
              roads={filteredRoads}
              intersections={liveData?.junctions || []}
              selectedRoadId={selectedRoad?.road_id}
              onSelectRoad={handleSelectRoad}
            />
          )}
        </div>

        {/* Road Details Inspector Panel */}
        <div className="card" style={{ display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}>
          <div>
            <div className="card-title">Selected Road Inspector</div>
            {selectedRoad ? (
              <div>
                <div style={{ fontSize: '16px', fontWeight: 700, color: '#ffffff', marginBottom: '4px' }}>
                  {selectedRoad.road_name}
                </div>
                <div style={{ fontSize: '12.5px', color: '#94a3b8', marginBottom: '14px' }}>
                  {selectedRoad.area_name} • {selectedRoad.road_class} • {(selectedRoad.distance_m / 1000).toFixed(2)} km
                </div>

                <div style={{ marginBottom: '16px' }}>
                  <span
                    className="badge"
                    style={{
                      backgroundColor: `${selectedRoad.color_code}26`,
                      color: selectedRoad.color_code,
                      fontSize: '12px',
                      padding: '5px 12px',
                    }}
                  >
                    {selectedRoad.congestion_label}
                  </span>
                </div>

                <table className="data-table">
                  <tbody>
                    <tr>
                      <td>Average Speed</td>
                      <td style={{ fontWeight: 700 }}>
                        {selectedRoad.current_speed_kmh !== null ? `${selectedRoad.current_speed_kmh} km/h` : 'Unavailable'}
                      </td>
                    </tr>
                    <tr>
                      <td>Free-Flow Speed</td>
                      <td>
                        {selectedRoad.free_flow_speed_kmh !== null ? `${selectedRoad.free_flow_speed_kmh} km/h` : 'Unavailable'}
                      </td>
                    </tr>
                    <tr>
                      <td>Est. Travel Time</td>
                      <td>
                        {selectedRoad.travel_time_sec !== null
                          ? `${(selectedRoad.travel_time_sec / 60).toFixed(1)} min (${selectedRoad.travel_time_sec}s)`
                          : 'Unavailable'}
                      </td>
                    </tr>
                    <tr>
                      <td>Expected Delay</td>
                      <td style={{ color: selectedRoad.expected_delay_sec > 60 ? '#fb923c' : '#cbd5e1' }}>
                        {selectedRoad.expected_delay_sec !== null ? `+${selectedRoad.expected_delay_sec} s` : 'Unavailable'}
                      </td>
                    </tr>
                    <tr>
                      <td>Traffic Density</td>
                      <td style={{ color: '#94a3b8' }}>Unavailable (Speed API Only)</td>
                    </tr>
                    <tr>
                      <td>Data Source</td>
                      <td style={{ fontSize: '11.5px' }}>
                        {selectedRoad.data_source}
                        {selectedRoad.is_demonstration && (
                          <span style={{ display: 'block', color: '#facc15' }}>Demonstration Profile (Non-Live)</span>
                        )}
                      </td>
                    </tr>
                  </tbody>
                </table>
              </div>
            ) : (
              <div style={{ padding: '40px 10px', textAlign: 'center', color: '#94a3b8', fontSize: '13px' }}>
                Click any colored road segment on the map to inspect its metrics and freshness metadata.
              </div>
            )}
          </div>

          {allRoads.length > 0 && (
            <div style={{ marginTop: '16px', paddingTop: '12px', borderTop: '1px solid rgba(148,163,184,0.14)' }}>
              <div style={{ fontSize: '11.5px', fontWeight: 600, color: '#94a3b8', marginBottom: '6px' }}>
                Quick Jump to Corridor:
              </div>
              <select
                className="form-select"
                value={selectedRoad?.road_id || ''}
                onChange={(e) => {
                  const found = allRoads.find((r) => r.road_id === e.target.value);
                  if (found) handleSelectRoad(found);
                }}
              >
                {allRoads.map((r) => (
                  <option key={r.road_id} value={r.road_id}>
                    {r.road_name} ({r.congestion_level})
                  </option>
                ))}
              </select>
            </div>
          )}
        </div>
      </div>

      {/* 5-Color Traffic Legend */}
      <div className="card">
        <div className="card-title">Road Traffic Color Legend</div>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(5, minmax(0, 1fr))', gap: '12px' }}>
          {TRAFFIC_LEGEND.map((item) => (
            <div
              key={item.key}
              style={{
                padding: '12px',
                borderRadius: '8px',
                borderLeft: `4px solid ${item.color}`,
                backgroundColor: 'rgba(15, 23, 42, 0.7)',
              }}
            >
              <strong style={{ color: item.color, display: 'block', fontSize: '13px', marginBottom: '3px' }}>
                {item.label}
              </strong>
              <span style={{ fontSize: '11.5px', color: '#94a3b8' }}>{item.desc}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
