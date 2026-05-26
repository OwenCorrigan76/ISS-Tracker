/**
 * Main ISS Tracker component - manages WebSocket connection and state.
 *
 * This is the primary container component that:
 * - Establishes and manages WebSocket connection lifecycle
 * - Maintains application state (position, connection status, last update)
 * - Renders child components (StatusIndicator, CoordinateDisplay)
 * - Displays header, footer, and informational content
 * - Handles cleanup on component unmount
 *
 * State management:
 * - position: Current ISS position data (null until first update)
 * - connected: WebSocket connection status (boolean)
 * - lastUpdate: Timestamp of most recent position update (string)
 *
 * @component
 * @returns {JSX.Element} Complete ISS tracker application
 *
 * @example
 * <ISSTracker />
 */

import { useState, useEffect } from 'react';
import { ISSWebSocket } from '../services/websocket';
import { CoordinateDisplay } from './CoordinateDisplay';
import { StatusIndicator } from './StatusIndicator';
import { EarthMap } from './EarthMap';

export function ISSTracker() {
  const [position, setPosition] = useState(null);
  const [connected, setConnected] = useState(false);
  const [lastUpdate, setLastUpdate] = useState(null);

  useEffect(() => {
    // Create WebSocket connection
    const ws = new ISSWebSocket(
      // onPositionUpdate callback
      (positionData) => {
        setPosition(positionData);
        setLastUpdate(positionData.timestamp);
      },
      // onConnectionChange callback
      (isConnected) => {
        setConnected(isConnected);
      }
    );

    // Connect to WebSocket
    ws.connect();

    // Cleanup on unmount
    return () => {
      ws.close();
    };
  }, []);

  return (
    <div className="iss-tracker">
      <header className="tracker-header">
        <h1>
          <span className="icon">🛰️</span>
          International Space Station
          <span className="subtitle">Real-Time Position Tracker</span>
        </h1>
      </header>

      <main className="tracker-content">
        <StatusIndicator connected={connected} lastUpdate={lastUpdate} />

        <div className="tracker-layout">
          <div className="map-container">
            <EarthMap position={position} />
          </div>

          <div className="data-panel">
            <CoordinateDisplay position={position} />

            <div className="info-box">
              <p className="info-text">
                Position updates automatically every 10 seconds
              </p>
              <p className="info-text secondary">
                Data source: <a href="https://wheretheiss.at" target="_blank" rel="noopener noreferrer">
                  Where The ISS At?
                </a>
              </p>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}
