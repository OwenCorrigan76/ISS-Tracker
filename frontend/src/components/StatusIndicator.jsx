/**
 * Component to display connection status and last update time.
 *
 * Features:
 * - Live connection status badge (connected/disconnected)
 * - Time since last update with auto-refresh every second
 * - Warning when data is stale (>30 seconds old)
 * - Formatted time display (seconds, minutes:seconds)
 *
 * @component
 * @param {Object} props
 * @param {boolean} props.connected - Whether WebSocket is connected
 * @param {string|null} props.lastUpdate - ISO 8601 timestamp of last position update
 * @returns {JSX.Element} Status indicator component
 *
 * @example
 * <StatusIndicator
 *   connected={true}
 *   lastUpdate="2026-05-19T14:30:00.000Z"
 * />
 */

import { useState, useEffect } from 'react';

export function StatusIndicator({ connected, lastUpdate }) {
  const [timeSinceUpdate, setTimeSinceUpdate] = useState(null);

  useEffect(() => {
    if (!lastUpdate) {
      setTimeSinceUpdate(null);
      return;
    }

    const updateTimer = () => {
      const now = new Date();
      const updateTime = new Date(lastUpdate);
      const diffSeconds = Math.floor((now - updateTime) / 1000);
      setTimeSinceUpdate(diffSeconds);
    };

    // Update immediately
    updateTimer();

    // Update every second
    const interval = setInterval(updateTimer, 1000);

    return () => clearInterval(interval);
  }, [lastUpdate]);

  const formatTimeSince = (seconds) => {
    if (seconds === null || seconds === undefined) return '—';
    if (seconds < 60) return `${seconds}s ago`;
    const minutes = Math.floor(seconds / 60);
    const remainingSeconds = seconds % 60;
    return `${minutes}m ${remainingSeconds}s ago`;
  };

  return (
    <div className="status-indicator">
      <div className="status-row">
        <div className="status-item">
          <span className="status-label">Connection:</span>
          <span className={`status-badge ${connected ? 'connected' : 'disconnected'}`}>
            <span className="status-dot"></span>
            {connected ? 'Connected' : 'Disconnected'}
          </span>
        </div>

        {lastUpdate && (
          <div className="status-item">
            <span className="status-label">Last Update:</span>
            <span className="status-value">
              {formatTimeSince(timeSinceUpdate)}
            </span>
          </div>
        )}
      </div>

      {timeSinceUpdate !== null && timeSinceUpdate > 30 && (
        <div className="warning">
          ⚠️ Data may be stale (no update in {timeSinceUpdate}s)
        </div>
      )}
    </div>
  );
}
