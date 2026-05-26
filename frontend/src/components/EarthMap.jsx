/**
 * EarthMap component - displays ISS position on a world map.
 *
 * Uses Leaflet directly via DOM manipulation for maximum compatibility.
 *
 * @component
 * @param {Object} props
 * @param {Object} props.position - ISS position data
 * @param {number} props.position.latitude - ISS latitude
 * @param {number} props.position.longitude - ISS longitude
 * @returns {JSX.Element} Interactive map with ISS position
 */

import { useEffect, useRef } from 'react';

export function EarthMap({ position }) {
  const mapContainerRef = useRef(null);
  const mapRef = useRef(null);
  const markerRef = useRef(null);
  const circleRef = useRef(null);

  useEffect(() => {
    // Only initialize map once
    if (!mapRef.current && mapContainerRef.current && window.L) {
      try {
        // Initialize map
        const map = window.L.map(mapContainerRef.current, {
          center: [0, 0],
          zoom: 3,
          scrollWheelZoom: true,
        });

        // Add tile layer
        window.L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
          attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
          maxZoom: 19,
        }).addTo(map);

        mapRef.current = map;
      } catch (error) {
        console.error('Error initializing map:', error);
      }
    }
  }, []);

  useEffect(() => {
    if (!mapRef.current || !position || !window.L) return;

    const map = mapRef.current;
    const lat = position.latitude;
    const lon = position.longitude;

    try {
      // Remove old marker and circle if they exist
      if (markerRef.current) {
        map.removeLayer(markerRef.current);
      }
      if (circleRef.current) {
        map.removeLayer(circleRef.current);
      }

      // Create custom icon
      const issIcon = window.L.divIcon({
        className: 'iss-marker',
        html: '<div class="iss-icon">🛰️</div>',
        iconSize: [40, 40],
        iconAnchor: [20, 20],
      });

      // Add ISS marker
      const marker = window.L.marker([lat, lon], { icon: issIcon }).addTo(map);
      marker.bindPopup(`
        <div class="iss-popup">
          <strong>International Space Station</strong><br/>
          <strong>Lat:</strong> ${lat.toFixed(4)}°<br/>
          <strong>Lon:</strong> ${lon.toFixed(4)}°<br/>
          <strong>Alt:</strong> ${position.altitude.toFixed(2)} km<br/>
          <strong>Velocity:</strong> ${position.velocity.toFixed(2)} km/h
        </div>
      `);

      // Add visibility circle (2000 km radius)
      const circle = window.L.circle([lat, lon], {
        color: '#00ff00',
        fillColor: '#00ff00',
        fillOpacity: 0.1,
        radius: 2000000, // 2000 km in meters
        weight: 2,
      }).addTo(map);

      // Update map view
      map.setView([lat, lon], map.getZoom());

      // Store references
      markerRef.current = marker;
      circleRef.current = circle;
    } catch (error) {
      console.error('Error updating map:', error);
    }
  }, [position]);

  return (
    <div className="earth-map">
      <div
        ref={mapContainerRef}
        style={{ height: '100%', width: '100%' }}
      />
    </div>
  );
}
