"""Unit tests for ISS API client."""

import pytest
from unittest.mock import Mock, patch
from datetime import datetime

from src.iss_client import ISSAPIClient
from src.models import ISSPosition


class TestISSAPIClient:
    """Test suite for ISS API client."""

    def setup_method(self):
        """Set up test fixtures."""
        self.api_url = "https://api.wheretheiss.at/v1/satellites/25544"
        self.client = ISSAPIClient(self.api_url)

    def test_client_initialization(self):
        """Test client initializes correctly."""
        assert self.client.api_url == self.api_url
        assert self.client.session is not None
        assert self.client.session.headers['Accept'] == 'application/json'

    @patch('src.iss_client.requests.Session.get')
    def test_fetch_position_success(self, mock_get):
        """Test successful position fetch."""
        # Mock API response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'id': 25544,
            'name': 'iss',
            'latitude': 40.7128,
            'longitude': -74.0060,
            'altitude': 408.5,
            'velocity': 27600.5,
            'timestamp': 1234567890,
            'visibility': 'daylight'
        }
        mock_get.return_value = mock_response

        # Fetch position
        position = self.client.fetch_position()

        # Assertions
        assert position is not None
        assert isinstance(position, ISSPosition)
        assert position.satellite_id == 25544
        assert position.latitude == 40.7128
        assert position.longitude == -74.0060
        assert position.altitude_km == 408.5
        assert position.velocity_kmh == 27600.5

    @patch('src.iss_client.requests.Session.get')
    def test_fetch_position_retry_on_error(self, mock_get):
        """Test retry logic on API error."""
        # Mock API to fail twice then succeed
        mock_response_error = Mock()
        mock_response_error.raise_for_status.side_effect = Exception("API Error")

        mock_response_success = Mock()
        mock_response_success.status_code = 200
        mock_response_success.json.return_value = {
            'id': 25544,
            'latitude': 0.0,
            'longitude': 0.0,
            'altitude': 400.0,
            'velocity': 27600.0,
            'timestamp': 1234567890,
        }

        mock_get.side_effect = [
            mock_response_error,
            mock_response_error,
            mock_response_success
        ]

        # Fetch position (should succeed after retries)
        position = self.client.fetch_position(max_retries=3)

        # Assertions
        assert position is not None
        assert mock_get.call_count == 3

    @patch('src.iss_client.requests.Session.get')
    def test_fetch_position_all_retries_fail(self, mock_get):
        """Test when all retries fail."""
        # Mock API to always fail
        mock_response = Mock()
        mock_response.raise_for_status.side_effect = Exception("API Error")
        mock_get.return_value = mock_response

        # Fetch position (should return None after all retries)
        position = self.client.fetch_position(max_retries=2)

        # Assertions
        assert position is None
        assert mock_get.call_count == 2

    @patch('src.iss_client.requests.Session.get')
    def test_fetch_position_parse_error(self, mock_get):
        """Test handling of malformed API response."""
        # Mock invalid API response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'invalid': 'data'
            # Missing required fields
        }
        mock_get.return_value = mock_response

        # Fetch position (should return None on parse error)
        position = self.client.fetch_position()

        # Assertions
        assert position is None

    def test_close_session(self):
        """Test session cleanup."""
        self.client.close()
        # Session should be closed (cannot make further requests)
