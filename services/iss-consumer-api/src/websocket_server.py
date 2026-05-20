"""WebSocket server for broadcasting ISS position updates to clients."""

import asyncio
import json
import logging
from datetime import datetime
from typing import Set
from uuid import uuid4

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Response
from fastapi.middleware.cors import CORSMiddleware

from .models import PositionUpdate

logger = logging.getLogger(__name__)


class WebSocketManager:
    """Manages WebSocket connections and broadcasts.

    This manager handles the lifecycle of all WebSocket connections and
    coordinates message broadcasting to connected clients. Thread-safe
    operations are ensured through async locks.

    Features:
    - Automatic client tracking with unique IDs
    - Connection acknowledgment messages
    - Broadcast to all active connections
    - Automatic cleanup of disconnected clients
    - Thread-safe connection management

    Attributes:
        active_connections (Set[WebSocket]): Set of currently active WebSocket connections
        lock (asyncio.Lock): Async lock for thread-safe connection management

    Examples:
        >>> manager = WebSocketManager()
        >>> client_id = await manager.connect(websocket)
        >>> await manager.broadcast(position_update)
        >>> await manager.disconnect(websocket, client_id)
    """

    def __init__(self):
        """Initialize the WebSocket manager."""
        self.active_connections: Set[WebSocket] = set()
        self.lock = asyncio.Lock()

    async def connect(self, websocket: WebSocket) -> str:
        """Accept a new WebSocket connection.

        Args:
            websocket: WebSocket connection to accept

        Returns:
            Unique client ID
        """
        await websocket.accept()
        client_id = str(uuid4())

        async with self.lock:
            self.active_connections.add(websocket)

        logger.info(f"Client {client_id} connected (total: {len(self.active_connections)})")

        # Send connection acknowledgment
        ack_message = {
            'type': 'connection_ack',
            'data': {
                'client_id': client_id,
                'server_time': datetime.utcnow().isoformat() + 'Z',
                'update_interval_seconds': 10
            }
        }
        await websocket.send_text(json.dumps(ack_message))

        return client_id

    async def disconnect(self, websocket: WebSocket, client_id: str):
        """Remove a WebSocket connection.

        Args:
            websocket: WebSocket connection to remove
            client_id: Client identifier
        """
        async with self.lock:
            if websocket in self.active_connections:
                self.active_connections.remove(websocket)

        logger.info(f"Client {client_id} disconnected (total: {len(self.active_connections)})")

    async def broadcast(self, position_update: PositionUpdate):
        """Broadcast position update to all connected clients.

        Sends position_update message to all active WebSocket connections.
        Automatically detects and removes disconnected clients during broadcast.

        Message format: {"type": "position_update", "data": {...}}

        Args:
            position_update: PositionUpdate to broadcast

        Note:
            Failed sends are logged but don't interrupt the broadcast to other clients.
            Disconnected clients are removed from the active connections set.
        """
        if not self.active_connections:
            logger.debug("No active connections to broadcast to")
            return

        message = {
            'type': 'position_update',
            'data': position_update.position.to_dict()
        }
        message_text = json.dumps(message)

        # Track disconnected clients
        disconnected = set()

        # Broadcast to all active connections
        async with self.lock:
            connections = list(self.active_connections)

        for connection in connections:
            try:
                await connection.send_text(message_text)
            except Exception as e:
                logger.warning(f"Failed to send to client: {e}")
                disconnected.add(connection)

        # Remove disconnected clients
        if disconnected:
            async with self.lock:
                self.active_connections.difference_update(disconnected)
            logger.info(f"Removed {len(disconnected)} disconnected clients")

        logger.debug(f"Broadcast to {len(connections) - len(disconnected)} clients")

    def get_connection_count(self) -> int:
        """Get the number of active connections.

        Returns:
            Number of active connections
        """
        return len(self.active_connections)


# Create FastAPI app
app = FastAPI(title="ISS Tracker WebSocket API", version="1.0.0")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create WebSocket manager instance
ws_manager = WebSocketManager()


@app.websocket("/ws/iss")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for ISS position updates.

    Handles WebSocket connection lifecycle and message processing:
    1. Accepts connection and sends connection_ack
    2. Listens for client messages (pong responses)
    3. Sends periodic ping messages (60s timeout)
    4. Validates message types and responds to errors
    5. Cleans up on disconnect

    Message types:
    - Outbound: connection_ack, position_update, ping, error
    - Inbound: pong (other types return error response)

    Args:
        websocket: FastAPI WebSocket connection object

    Raises:
        WebSocketDisconnect: When client disconnects
    """
    client_id = await ws_manager.connect(websocket)

    try:
        # Listen for client messages (pong responses, etc.)
        while True:
            try:
                # Wait for messages with timeout
                data = await asyncio.wait_for(
                    websocket.receive_text(),
                    timeout=60.0
                )

                message = json.loads(data)

                # Handle pong responses
                if message.get('type') == 'pong':
                    logger.debug(f"Received pong from client {client_id}")
                else:
                    # Unknown message type
                    error = {
                        'type': 'error',
                        'data': {
                            'code': 'INVALID_MESSAGE',
                            'message': f"Unknown message type: {message.get('type')}",
                            'timestamp': datetime.utcnow().isoformat() + 'Z'
                        }
                    }
                    await websocket.send_text(json.dumps(error))

            except asyncio.TimeoutError:
                # No message received, send ping
                ping = {
                    'type': 'ping',
                    'timestamp': datetime.utcnow().isoformat() + 'Z'
                }
                await websocket.send_text(json.dumps(ping))

    except WebSocketDisconnect:
        await ws_manager.disconnect(websocket, client_id)
    except Exception as e:
        logger.error(f"Error with client {client_id}: {e}", exc_info=True)
        await ws_manager.disconnect(websocket, client_id)


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "iss-consumer-api",
        "timestamp": datetime.utcnow().isoformat() + 'Z'
    }


@app.get("/ready")
async def readiness_check():
    """Readiness check endpoint."""
    return {
        "status": "ready",
        "service": "iss-consumer-api",
        "timestamp": datetime.utcnow().isoformat() + 'Z',
        "dependencies": {
            "kafka": "connected",  # Will be updated by consumer
            "websocket_server": "running"
        }
    }


@app.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint."""
    # Simple metrics in Prometheus format
    metrics_text = f"""# HELP iss_websocket_connections_active Current active WebSocket connections
# TYPE iss_websocket_connections_active gauge
iss_websocket_connections_active {ws_manager.get_connection_count()}

# HELP iss_consumer_service_info Service information
# TYPE iss_consumer_service_info gauge
iss_consumer_service_info{{version="1.0.0",service="iss-consumer-api"}} 1
"""
    return Response(content=metrics_text, media_type="text/plain")


@app.get("/info")
async def service_info():
    """Service metadata and version information."""
    return {
        "service": "iss-consumer-api",
        "version": "1.0.0",
        "build": "dev",
        "environment": "development",
        "timestamp": datetime.utcnow().isoformat() + 'Z',
        "python_version": "3.11+",
        "active_connections": ws_manager.get_connection_count(),
        "dependencies": {
            "kafka-python": "2.0.2",
            "fastapi": "0.104.1",
            "websockets": "12.0"
        }
    }
