"""Contract tests for WebSocket API."""

import pytest
import json
from fastapi.testclient import TestClient

from src.websocket_server import app
from src.models import ISSPosition, PositionUpdate


class TestWebSocketAPI:
    """Test suite for WebSocket API contract."""

    def setup_method(self):
        """Set up test fixtures."""
        self.client = TestClient(app)

    def test_health_endpoint(self):
        """Test /health endpoint returns healthy status."""
        response = self.client.get("/health")

        assert response.status_code == 200
        data = response.json()
        assert data['status'] == 'healthy'
        assert data['service'] == 'iss-consumer-api'
        assert 'timestamp' in data

    def test_ready_endpoint(self):
        """Test /ready endpoint returns readiness status."""
        response = self.client.get("/ready")

        assert response.status_code == 200
        data = response.json()
        assert data['status'] == 'ready'
        assert data['service'] == 'iss-consumer-api'
        assert 'dependencies' in data
        assert data['dependencies']['websocket_server'] == 'running'

    def test_metrics_endpoint(self):
        """Test /metrics endpoint returns Prometheus format."""
        response = self.client.get("/metrics")

        assert response.status_code == 200
        assert response.headers['content-type'] == 'text/plain; charset=utf-8'
        content = response.text
        assert 'iss_websocket_connections_active' in content
        assert 'TYPE' in content
        assert 'HELP' in content

    def test_info_endpoint(self):
        """Test /info endpoint returns service metadata."""
        response = self.client.get("/info")

        assert response.status_code == 200
        data = response.json()
        assert data['service'] == 'iss-consumer-api'
        assert data['version'] == '1.0.0'
        assert 'active_connections' in data
        assert 'dependencies' in data

    def test_websocket_connection(self):
        """Test WebSocket connection handshake."""
        with self.client.websocket_connect("/ws/iss") as websocket:
            # Should receive connection_ack immediately
            data = websocket.receive_json()

            assert data['type'] == 'connection_ack'
            assert 'client_id' in data['data']
            assert 'server_time' in data['data']
            assert data['data']['update_interval_seconds'] == 10

    def test_websocket_ping_pong(self):
        """Test WebSocket ping/pong mechanism."""
        with self.client.websocket_connect("/ws/iss") as websocket:
            # Receive connection ack
            websocket.receive_json()

            # Send pong
            pong = {
                'type': 'pong',
                'timestamp': '2026-05-19T14:30:00.000Z'
            }
            websocket.send_json(pong)

            # Connection should remain open (no error)

    def test_websocket_unknown_message(self):
        """Test WebSocket handles unknown message types."""
        with self.client.websocket_connect("/ws/iss") as websocket:
            # Receive connection ack
            websocket.receive_json()

            # Send unknown message type
            unknown = {
                'type': 'unknown_type',
                'data': {}
            }
            websocket.send_json(unknown)

            # Should receive error response
            data = websocket.receive_json()
            assert data['type'] == 'error'
            assert data['data']['code'] == 'INVALID_MESSAGE'

    def test_position_update_message_format(self):
        """Test position update message conforms to contract."""
        # Create test position
        position = ISSPosition(
            timestamp="2026-05-19T14:30:00Z",
            satellite_id=25544,
            latitude=40.7128,
            longitude=-74.0060,
            altitude_km=408.123,
            velocity_kmh=27600.456,
            visibility="daylight"
        )

        position_dict = position.to_dict()

        # Verify contract fields
        assert 'timestamp' in position_dict
        assert 'satellite_id' in position_dict
        assert 'latitude' in position_dict
        assert 'longitude' in position_dict
        assert 'altitude_km' in position_dict
        assert 'velocity_kmh' in position_dict
        assert 'visibility' in position_dict

        # Verify types
        assert isinstance(position_dict['timestamp'], str)
        assert isinstance(position_dict['satellite_id'], int)
        assert isinstance(position_dict['latitude'], float)
        assert isinstance(position_dict['longitude'], float)

        # Verify values
        assert position_dict['satellite_id'] == 25544
        assert -90 <= position_dict['latitude'] <= 90
        assert -180 <= position_dict['longitude'] <= 180
        assert position_dict['altitude_km'] > 0
        assert position_dict['velocity_kmh'] > 0
