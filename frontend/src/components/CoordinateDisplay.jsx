/**
 * Component to display ISS coordinates.
 *
 * Displays latitude, longitude, altitude, and velocity in a grid layout.
 * Includes optional visibility badge. Shows placeholder text when no data available.
 *
 * Formatting:
 * - Coordinates: 4 decimal places
 * - Altitude/Velocity: 2 decimal places
 * - Missing values: em dash (—)
 *
 * @component
 * @param {Object} props
 * @param {Object|null} props.position - ISS position data or null
 * @param {number} props.position.latitude - Latitude in decimal degrees
 * @param {number} props.position.longitude - Longitude in decimal degrees
 * @param {number} props.position.altitude_km - Altitude in kilometers
 * @param {number} props.position.velocity_kmh - Velocity in km/h
 * @param {string} [props.position.visibility] - Visibility status (daylight, eclipsed, etc.)
 * @returns {JSX.Element} Coordinate display component
 *
 * @example
 * <CoordinateDisplay position={{
 *   latitude: 40.7128,
 *   longitude: -74.0060,
 *   altitude_km: 408.5,
 *   velocity_kmh: 27600.0,
 *   visibility: 'daylight'
 * }} />
 */
export function CoordinateDisplay({ position }) {
  if (!position) {
    return (
      <div className="coordinate-display">
        <p className="no-data">Waiting for position data...</p>
      </div>
    );
  }

  // Format coordinates to 4 decimal places
  const formatCoordinate = (value) => {
    return typeof value === 'number' ? value.toFixed(4) : '—';
  };

  // Format other values to 2 decimal places
  const formatValue = (value) => {
    return typeof value === 'number' ? value.toFixed(2) : '—';
  };

  return (
    <div className="coordinate-display">
      <div className="coordinate-grid">
        <div className="coordinate-item">
          <span className="label">Latitude</span>
          <span className="value">{formatCoordinate(position.latitude)}°</span>
        </div>

        <div className="coordinate-item">
          <span className="label">Longitude</span>
          <span className="value">{formatCoordinate(position.longitude)}°</span>
        </div>

        <div className="coordinate-item">
          <span className="label">Altitude</span>
          <span className="value">{formatValue(position.altitude_km)} km</span>
        </div>

        <div className="coordinate-item">
          <span className="label">Velocity</span>
          <span className="value">{formatValue(position.velocity_kmh)} km/h</span>
        </div>
      </div>

      {position.visibility && (
        <div className="visibility">
          <span className="label">Visibility:</span>
          <span className={`badge ${position.visibility}`}>
            {position.visibility}
          </span>
        </div>
      )}
    </div>
  );
}
