# WebSocket API Contract: Real-Time ISS Positions

**Version**: 1.0  
**Endpoint**: `ws://[host]:[port]/ws/iss`  
**Date**: 2026-05-19

## Overview

This contract defines the WebSocket protocol for real-time ISS position updates between the backend consumer/API service and frontend clients.

## Connection

### Endpoint

```
ws://localhost:8000/ws/iss         # Development
wss://iss-tracker.example.com/ws/iss  # Production (with TLS)
```

### Handshake

**Client Request**:
```http
GET /ws/iss HTTP/1.1
Host: localhost:8000
Upgrade: websocket
Connection: Upgrade
Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==
Sec-WebSocket-Version: 13
```

**Server Response** (success):
```http
HTTP/1.1 101 Switching Protocols
Upgrade: websocket
Connection: Upgrade
Sec-WebSocket-Accept: s3pPLMBiTxaQ9kYGzzhZRbK+xOo=
```

**Server Response** (failure):
```http
HTTP/1.1 400 Bad Request
Content-Type: application/json

{
  "error": "Invalid WebSocket handshake"
}
```

## Message Protocol

### Server → Client Messages

#### 1. Position Update (Primary Message)

**Frequency**: Every 10 seconds (when new Kafka message received)  
**Format**: JSON

```json
{
  "type": "position_update",
  "data": {
    "timestamp": "2026-05-19T14:30:00.000Z",
    "satellite_id": 25544,
    "latitude": 40.7128,
    "longitude": -74.0060,
    "altitude_km": 408.123,
    "velocity_kmh": 27600.456,
    "visibility": "daylight"
  }
}
```

**Fields**:
- `type` (string, required): Always "position_update"
- `data` (object, required): ISSPosition object (see data-model.md)

#### 2. Connection Acknowledgment

**When**: Immediately after successful connection  
**Format**: JSON

```json
{
  "type": "connection_ack",
  "data": {
    "client_id": "550e8400-e29b-41d4-a716-446655440000",
    "server_time": "2026-05-19T14:30:00.000Z",
    "update_interval_seconds": 10
  }
}
```

**Fields**:
- `type` (string, required): Always "connection_ack"
- `data.client_id` (string, required): Unique client session ID
- `data.server_time` (string, required): Current server time in UTC
- `data.update_interval_seconds` (integer, required): Expected update frequency

#### 3. Error Message

**When**: Processing error or invalid client message  
**Format**: JSON

```json
{
  "type": "error",
  "data": {
    "code": "INVALID_MESSAGE",
    "message": "Received message does not match expected format",
    "timestamp": "2026-05-19T14:30:00.000Z"
  }
}
```

**Error Codes**:
- `INVALID_MESSAGE`: Client sent malformed message
- `RATE_LIMIT`: Client sending messages too frequently
- `INTERNAL_ERROR`: Server-side processing error

#### 4. Ping (Heartbeat)

**Frequency**: Every 30 seconds  
**Format**: JSON

```json
{
  "type": "ping",
  "timestamp": "2026-05-19T14:30:00.000Z"
}
```

### Client → Server Messages

#### 1. Pong (Heartbeat Response)

**When**: In response to server ping  
**Format**: JSON

```json
{
  "type": "pong",
  "timestamp": "2026-05-19T14:30:00.100Z"
}
```

**Required**: Clients must respond to pings within 5 seconds or connection will be closed

#### 2. Subscription Preferences (Future Enhancement)

Not implemented in MVP. Reserved for future use:

```json
{
  "type": "subscribe",
  "data": {
    "satellites": [25544],
    "fields": ["latitude", "longitude", "altitude_km"]
  }
}
```

## Connection Lifecycle

### Connection Flow

```text
Client                           Server
  |                                |
  |--- WebSocket Handshake ------->|
  |<-- 101 Switching Protocols ----|
  |                                |
  |<-- connection_ack -------------|
  |                                |
  |<-- position_update ------------|
  |    (every 10 seconds)          |
  |<-- position_update ------------|
  |                                |
  |<-- ping -----------------------|
  |--- pong ---------------------->|
  |                                |
  |--- Close Frame (1000) -------->|
  |<-- Close Frame (1000) ---------|
  |                                |
```

### Graceful Disconnection

**Client-Initiated**:
```javascript
websocket.close(1000, "Normal closure");
```

**Server-Initiated** (timeout):
```python
await websocket.close(code=1000, reason="Idle timeout")
```

**Close Codes**:
- `1000`: Normal closure
- `1001`: Going away (client navigating away)
- `1002`: Protocol error
- `1006`: Abnormal closure (connection lost)
- `1011`: Server error

### Reconnection Strategy

**Client Behavior**:
1. Detect disconnection (close event or error)
2. Wait initial delay (1 second)
3. Attempt reconnection
4. If failed, exponential backoff (2s, 4s, 8s, ..., max 60s)
5. Continue attempts indefinitely or until user navigates away

**JavaScript Example**:
```javascript
let reconnectDelay = 1000;
const maxReconnectDelay = 60000;

function connect() {
  const ws = new WebSocket('ws://localhost:8000/ws/iss');
  
  ws.onopen = () => {
    console.log('Connected');
    reconnectDelay = 1000; // Reset delay on successful connection
  };
  
  ws.onclose = (event) => {
    console.log(`Disconnected: ${event.code} - ${event.reason}`);
    setTimeout(() => {
      reconnectDelay = Math.min(reconnectDelay * 2, maxReconnectDelay);
      connect(); // Reconnect
    }, reconnectDelay);
  };
  
  ws.onerror = (error) => {
    console.error('WebSocket error:', error);
    ws.close();
  };
  
  ws.onmessage = (event) => {
    const message = JSON.parse(event.data);
    handleMessage(message);
  };
}
```

## Server Implementation

### FastAPI WebSocket Endpoint

```python
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from typing import Set
import asyncio
import json
from datetime import datetime
from uuid import uuid4

app = FastAPI()

# Active WebSocket connections
active_connections: Set[WebSocket] = set()

@app.websocket("/ws/iss")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    client_id = str(uuid4())
    active_connections.add(websocket)
    
    try:
        # Send connection acknowledgment
        ack_message = {
            "type": "connection_ack",
            "data": {
                "client_id": client_id,
                "server_time": datetime.utcnow().isoformat() + 'Z',
                "update_interval_seconds": 10
            }
        }
        await websocket.send_text(json.dumps(ack_message))
        
        # Listen for client messages (pongs, etc.)
        while True:
            try:
                data = await asyncio.wait_for(
                    websocket.receive_text(),
                    timeout=60.0  # 60 second timeout
                )
                message = json.loads(data)
                
                if message.get('type') == 'pong':
                    # Heartbeat received, client is alive
                    pass
                else:
                    # Unknown message type
                    error = {
                        "type": "error",
                        "data": {
                            "code": "INVALID_MESSAGE",
                            "message": f"Unknown message type: {message.get('type')}",
                            "timestamp": datetime.utcnow().isoformat() + 'Z'
                        }
                    }
                    await websocket.send_text(json.dumps(error))
                    
            except asyncio.TimeoutError:
                # No message received, client may be idle
                # Send ping to check if alive
                ping = {
                    "type": "ping",
                    "timestamp": datetime.utcnow().isoformat() + 'Z'
                }
                await websocket.send_text(json.dumps(ping))
                
    except WebSocketDisconnect:
        active_connections.remove(websocket)
        print(f"Client {client_id} disconnected")
    except Exception as e:
        print(f"Error with client {client_id}: {e}")
        active_connections.remove(websocket)

async def broadcast_position_update(position_data: dict):
    """Broadcast position update to all connected clients"""
    message = {
        "type": "position_update",
        "data": position_data
    }
    message_text = json.dumps(message)
    
    # Send to all active connections
    disconnected = set()
    for connection in active_connections:
        try:
            await connection.send_text(message_text)
        except Exception:
            # Mark for removal if send fails
            disconnected.add(connection)
    
    # Clean up disconnected clients
    active_connections.difference_update(disconnected)
```

## Client Implementation

### JavaScript/React Example

```javascript
import { useEffect, useState } from 'react';

function useISSWebSocket(url) {
  const [position, setPosition] = useState(null);
  const [connected, setConnected] = useState(false);
  const [ws, setWs] = useState(null);

  useEffect(() => {
    let reconnectTimeout;
    let reconnectDelay = 1000;

    function connect() {
      const websocket = new WebSocket(url);

      websocket.onopen = () => {
        console.log('WebSocket connected');
        setConnected(true);
        reconnectDelay = 1000;
      };

      websocket.onclose = (event) => {
        console.log(`WebSocket closed: ${event.code}`);
        setConnected(false);
        
        // Reconnect with exponential backoff
        reconnectTimeout = setTimeout(() => {
          reconnectDelay = Math.min(reconnectDelay * 2, 60000);
          connect();
        }, reconnectDelay);
      };

      websocket.onerror = (error) => {
        console.error('WebSocket error:', error);
      };

      websocket.onmessage = (event) => {
        const message = JSON.parse(event.data);
        
        switch (message.type) {
          case 'connection_ack':
            console.log('Connection acknowledged:', message.data);
            break;
          
          case 'position_update':
            setPosition(message.data);
            break;
          
          case 'ping':
            // Respond with pong
            websocket.send(JSON.stringify({
              type: 'pong',
              timestamp: new Date().toISOString()
            }));
            break;
          
          case 'error':
            console.error('Server error:', message.data);
            break;
        }
      };

      setWs(websocket);
    }

    connect();

    // Cleanup on unmount
    return () => {
      clearTimeout(reconnectTimeout);
      if (ws) {
        ws.close(1000, 'Component unmounting');
      }
    };
  }, [url]);

  return { position, connected };
}

export default useISSWebSocket;
```

## Performance Considerations

### Server-Side

- **Max Connections**: 1000 per instance (configurable)
- **Message Broadcast Time**: <50ms for 100 concurrent clients
- **Memory per Connection**: ~10KB (WebSocket overhead + buffer)
- **Heartbeat Interval**: 30 seconds (balance between detection and overhead)

### Client-Side

- **Message Processing**: <5ms per message
- **Reconnection Backoff**: Max 60 seconds
- **Buffer Size**: Default browser WebSocket buffer (typically 64KB)

## Security

### Authentication (Future)

Not implemented in MVP. For future:
- JWT token in query parameter: `ws://host/ws/iss?token=<jwt>`
- Validate token on connection handshake
- Reject with 401 if invalid

### Rate Limiting

- Max 1 client message per second (excluding pongs)
- Exceeding limit results in `RATE_LIMIT` error and connection closure

### CORS

WebSocket upgrade requests respect CORS policies configured on the HTTP server.

## Monitoring

### Metrics

- `iss.websocket.connections.active` (gauge): Current connected clients
- `iss.websocket.connections.total` (counter): Total connections established
- `iss.websocket.disconnections.total` (counter): Total disconnections
- `iss.websocket.messages.sent.total` (counter): Messages sent to clients
- `iss.websocket.errors.total` (counter): Errors encountered

### Health Check

REST endpoint for connection health:

```http
GET /health/websocket
```

Response:
```json
{
  "active_connections": 47,
  "status": "healthy"
}
```

## Testing

### Contract Tests

```python
import pytest
from fastapi.testclient import TestClient
from app import app

def test_websocket_connection():
    client = TestClient(app)
    
    with client.websocket_connect("/ws/iss") as websocket:
        # Receive connection ack
        data = websocket.receive_json()
        assert data['type'] == 'connection_ack'
        assert 'client_id' in data['data']
        
        # Send pong
        websocket.send_json({'type': 'pong', 'timestamp': '2026-05-19T14:30:00.000Z'})
        
        # Connection should remain open
        assert websocket
```

## Versioning

**Current Version**: 1.0

**Breaking Changes** (require version bump):
- Changing message structure
- Removing message types
- Changing connection handshake

**Non-Breaking Changes**:
- Adding new optional message types
- Adding new optional fields to existing messages

**Migration Path**: Use versioned endpoints (`/ws/v2/iss`) for major changes

## References

- WebSocket Protocol: RFC 6455
- FastAPI WebSockets: https://fastapi.tiangolo.com/advanced/websockets/
- JavaScript WebSocket API: https://developer.mozilla.org/en-US/docs/Web/API/WebSocket
