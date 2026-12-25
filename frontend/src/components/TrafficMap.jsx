import React, { useEffect, useState } from 'react';
import { MapContainer, TileLayer, CircleMarker, Popup, Polyline, useMap } from 'react-leaflet';
import { MAP_CENTER, MAP_ZOOM } from '../utils/constants';

function MapViewportUpdater({ center, zoom }) {
  const map = useMap();
  useEffect(() => {
    if (center && center.length === 2) {
      map.flyTo(center, zoom || 12, { duration: 0.65 });
    }
  }, [center?.[0], center?.[1], zoom, map]);
  return null;
}

export default function TrafficMap({
  center = MAP_CENTER,
  zoom = MAP_ZOOM,
  roads = [],
  intersections = [],
  routes = [],
  routePath = null,
  routeColor = '#22c55e',
  selectedRoadId = null,
  onSelectRoad = null,
  darkTiles = true,
}) {
  const [tileMode, setTileMode] = useState(darkTiles ? 'dark' : 'osm');

  const tileUrl =
    tileMode === 'dark'
      ? 'https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png'
      : 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png';

  const attribution =
    tileMode === 'dark'
      ? '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> &copy; <a href="https://carto.com/attributions">CARTO</a>'
      : '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors';

  return (
    <div className="map-container" style={{ position: 'relative' }}>
      <div style={{ position: 'absolute', top: '12px', right: '12px', zIndex: 450, display: 'flex', gap: '6px' }}>
        <button
          type="button"
          className="btn btn-secondary"
          onClick={() => setTileMode((m) => (m === 'dark' ? 'osm' : 'dark'))}
          style={{ padding: '5px 10px', fontSize: '11px', backgroundColor: 'rgba(15, 23, 42, 0.9)' }}
        >
          {tileMode === 'dark' ? 'Standard OSM Map' : 'Dark City Map'}
        </button>
      </div>

      <MapContainer
        center={center}
        zoom={zoom}
        style={{ height: '100%', width: '100%' }}
        scrollWheelZoom={true}
      >
        <MapViewportUpdater center={center} zoom={zoom} />
        <TileLayer attribution={attribution} url={tileUrl} />

        {/* Traffic-Coloured Road Segments (Green/Yellow/Orange/Red/Grey) */}
        {roads.map((road) => {
          const isSelected = selectedRoadId === road.road_id;
          const color = road.color_code || '#9ca3af';
          return (
            <Polyline
              key={road.road_id}
              positions={road.coordinates || []}
              pathOptions={{
                color,
                weight: isSelected ? 8 : 5,
                opacity: isSelected ? 1.0 : 0.85,
              }}
              eventHandlers={{
                click: () => {
                  if (onSelectRoad) onSelectRoad(road);
                },
              }}
            >
              <Popup>
                <div style={{ minWidth: '210px', fontSize: '12px', lineHeight: 1.5 }}>
                  <div style={{ fontWeight: 700, fontSize: '13px', marginBottom: '4px', color: '#ffffff' }}>
                    {road.road_name}
                  </div>
                  <div style={{ color: '#94a3b8', marginBottom: '8px' }}>{road.area_name}</div>
                  <div>
                    <strong>Condition:</strong>{' '}
                    <span style={{ color, fontWeight: 700 }}>{road.congestion_label || road.congestion_level}</span>
                  </div>
                  <div>
                    <strong>Current Speed:</strong>{' '}
                    {road.current_speed_kmh !== null && road.current_speed_kmh !== undefined
                      ? `${road.current_speed_kmh} km/h`
                      : 'Unavailable'}
                  </div>
                  <div>
                    <strong>Est. Travel Time:</strong>{' '}
                    {road.travel_time_sec !== null && road.travel_time_sec !== undefined
                      ? `${Math.round(road.travel_time_sec / 60 * 10) / 10} min`
                      : 'Unavailable'}
                  </div>
                  <div>
                    <strong>Source:</strong> {road.data_source}
                  </div>
                  {road.observed_at && (
                    <div style={{ color: '#94a3b8', fontSize: '11px', marginTop: '4px' }}>
                      Updated: {new Date(road.observed_at).toLocaleTimeString()}
                    </div>
                  )}
                </div>
              </Popup>
            </Polyline>
          );
        })}

        {/* Intersection / Junction Pins */}
        {intersections.map((node) => {
          const color = node.marker_color || '#9ca3af';
          return (
            <CircleMarker
              key={node.id}
              center={[node.latitude, node.longitude]}
              radius={7}
              pathOptions={{
                fillColor: color,
                color: '#0f172a',
                weight: 2,
                fillOpacity: 0.95,
              }}
            >
              <Popup>
                <div style={{ minWidth: '190px', fontSize: '12px', lineHeight: 1.5 }}>
                  <div style={{ fontWeight: 700, fontSize: '13px', color: '#ffffff' }}>{node.name}</div>
                  <div style={{ color: '#94a3b8', marginBottom: '6px' }}>
                    {node.area ? `${node.area} • ` : ''}{node.id}
                  </div>
                  <div>
                    <strong>Status:</strong>{' '}
                    <span style={{ color, fontWeight: 700 }}>{node.congestion_level || 'Unavailable'}</span>
                  </div>
                  <div>
                    <strong>Avg Speed:</strong>{' '}
                    {node.avg_speed_kmh !== null && node.avg_speed_kmh !== undefined
                      ? `${node.avg_speed_kmh} km/h`
                      : node.current_speed_kmh !== undefined
                      ? `${node.current_speed_kmh} km/h`
                      : 'Unavailable'}
                  </div>
                  {node.data_source && (
                    <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '4px' }}>
                      Source: {node.data_source}
                    </div>
                  )}
                </div>
              </Popup>
            </CircleMarker>
          );
        })}

        {/* Multi-Route Polylines (Best + Alternative 1 + Alternative 2) */}
        {routes.map((rt, idx) => (
          <Polyline
            key={`route-${rt.route_rank || idx}`}
            positions={rt.coordinates || []}
            pathOptions={{
              color: rt.route_color || (idx === 0 ? '#22c55e' : idx === 1 ? '#38bdf8' : '#a855f7'),
              weight: idx === 0 ? 6 : 4,
              opacity: idx === 0 ? 0.95 : 0.78,
              dashArray: idx === 0 ? null : '9, 7',
            }}
          >
            <Popup>
              <div style={{ fontSize: '12px' }}>
                <strong>{rt.label}</strong>
                <div>Distance: {rt.distance_km ? `${rt.distance_km} km` : `${rt.distance_m} m`}</div>
                <div>Est. Travel Time: {rt.estimated_travel_time_min} min</div>
                <div>Source: {rt.source}</div>
              </div>
            </Popup>
          </Polyline>
        ))}

        {/* Single Legacy Route Fallback */}
        {(!routes || routes.length === 0) && routePath && routePath.length > 1 && (
          <Polyline
            positions={routePath}
            pathOptions={{
              color: routeColor,
              weight: 5,
              opacity: 0.9,
            }}
          />
        )}
      </MapContainer>
    </div>
  );
}
