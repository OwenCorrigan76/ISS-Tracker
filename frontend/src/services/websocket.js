/**
 * WebSocket client for ISS position updates with automatic reconnection.
 *
 * This client manages the WebSocket connection lifecycle, handles incoming messages,
 * and implements exponential backoff reconnection strategy on disconnection.
 *
 * Features:
 * - Automatic reconnection with exponential backoff (1s to 60s max)
 * - Message type routing (connection_ack, position_update, ping/pong, error)
 * - Connection state callbacks for UI updates
 * - Graceful cleanup on intentional close
 *
 * @example
 * const ws = new ISSWebSocket(
 *   (position) => console.log('Position:', position),
 *   (connected) => console.log('Connected:', connected)
 * );
 * ws.connect();
 * // Later: ws.close();
 */

const WS_URL = import.meta.env.VITE_WS_URL || 'ws://localhost:8000/ws/iss';

/**
 * @typedef {Object} PositionData
 * @property {string} timestamp - ISO 8601 timestamp
 * @property {number} satellite_id - NORAD catalog ID (25544 for ISS)
 * @property {number} latitude - Latitude in decimal degrees (-90 to 90)
 * @property {number} longitude - Longitude in decimal degrees (-180 to 180)
 * @property {number} altitude_km - Altitude in kilometers
 * @property {number} velocity_kmh - Velocity in km/h
 * @property {string} [visibility] - Visibility status
 */

export class ISSWebSocket {
  /**
   * Create a WebSocket client for ISS position updates.
   *
   * @param {function(PositionData): void} onPositionUpdate - Callback when position data received
   * @param {function(boolean): void} onConnectionChange - Callback when connection state changes
   */
  constructor(onPositionUpdate, onConnectionChange) {
    this.ws = null;
    this.onPositionUpdate = onPositionUpdate;
    this.onConnectionChange = onConnectionChange;
    this.reconnectDelay = 1000; // Start with 1 second
    this.maxReconnectDelay = 60000; // Max 60 seconds
    this.reconnectTimeout = null;
    this.isIntentionallyClosed = false;
  }

  /**
   * Establish WebSocket connection to the server.
   *
   * Sets up event handlers for open, message, close, and error events.
   * Automatically sends connection state changes to onConnectionChange callback.
   * On close, schedules reconnection unless intentionally closed.
   */
  connect() {
    try {
      console.log(`Connecting to WebSocket: ${WS_URL}`);
      this.ws = new WebSocket(WS_URL);

      this.ws.onopen = () => {
        console.log('WebSocket connected');
        this.reconnectDelay = 1000; // Reset delay on successful connection
        if (this.onConnectionChange) {
          this.onConnectionChange(true);
        }
      };

      this.ws.onmessage = (event) => {
        try {
          const message = JSON.parse(event.data);
          this.handleMessage(message);
        } catch (error) {
          console.error('Failed to parse WebSocket message:', error);
        }
      };

      this.ws.onclose = (event) => {
        console.log(`WebSocket closed: ${event.code} - ${event.reason}`);
        if (this.onConnectionChange) {
          this.onConnectionChange(false);
        }

        // Attempt reconnection if not intentionally closed
        if (!this.isIntentionallyClosed) {
          this.scheduleReconnect();
        }
      };

      this.ws.onerror = (error) => {
        console.error('WebSocket error:', error);
      };
    } catch (error) {
      console.error('Failed to create WebSocket connection:', error);
      this.scheduleReconnect();
    }
  }

  /**
   * Route incoming WebSocket messages by type.
   *
   * Handles:
   * - connection_ack: Initial acknowledgment from server
   * - position_update: New ISS position data (calls onPositionUpdate)
   * - ping: Server heartbeat (responds with pong)
   * - error: Server error message
   *
   * @param {Object} message - Parsed JSON message from server
   * @param {string} message.type - Message type identifier
   * @param {Object} message.data - Message payload
   */
  handleMessage(message) {
    switch (message.type) {
      case 'connection_ack':
        console.log('Connection acknowledged:', message.data);
        break;

      case 'position_update':
        if (this.onPositionUpdate) {
          this.onPositionUpdate(message.data);
        }
        break;

      case 'ping':
        // Respond with pong
        this.send({
          type: 'pong',
          timestamp: new Date().toISOString()
        });
        break;

      case 'error':
        console.error('Server error:', message.data);
        break;

      default:
        console.warn('Unknown message type:', message.type);
    }
  }

  /**
   * Send data to server if connection is open.
   *
   * @param {Object} data - Data to send (will be JSON stringified)
   */
  send(data) {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify(data));
    }
  }

  /**
   * Schedule reconnection with exponential backoff.
   *
   * Implements exponential backoff:
   * - 1st retry: 1 second
   * - 2nd retry: 2 seconds
   * - 3rd retry: 4 seconds
   * - ... up to 60 seconds max
   *
   * Resets delay to 1 second on successful connection.
   */
  scheduleReconnect() {
    // Clear any existing reconnect timeout
    if (this.reconnectTimeout) {
      clearTimeout(this.reconnectTimeout);
    }

    console.log(`Reconnecting in ${this.reconnectDelay / 1000} seconds...`);

    this.reconnectTimeout = setTimeout(() => {
      this.connect();
      // Exponential backoff up to max delay
      this.reconnectDelay = Math.min(this.reconnectDelay * 2, this.maxReconnectDelay);
    }, this.reconnectDelay);
  }

  /**
   * Close the WebSocket connection intentionally.
   *
   * Sets intentionally closed flag to prevent automatic reconnection.
   * Clears any pending reconnection timeouts.
   */
  close() {
    this.isIntentionallyClosed = true;
    if (this.reconnectTimeout) {
      clearTimeout(this.reconnectTimeout);
    }
    if (this.ws) {
      this.ws.close(1000, 'Client closing');
    }
  }
}
