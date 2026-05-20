"""ISS API client with error handling and retry logic."""

import logging
import time
import requests
from typing import Optional
from datetime import datetime

from .models import ISSPosition

logger = logging.getLogger(__name__)


class ISSAPIClient:
    """Client for fetching ISS position data from the API.

    This client handles HTTP communication with the ISS tracking API, including
    connection management, error handling, and automatic retry logic with
    exponential backoff.

    The client maintains a persistent HTTP session for connection pooling and
    includes appropriate headers for API compatibility.

    Attributes:
        api_url (str): URL of the ISS position API endpoint
        session (requests.Session): HTTP session for connection pooling

    Examples:
        >>> client = ISSAPIClient('https://api.wheretheiss.at/v1/satellites/25544')
        >>> position = client.fetch_position()
        >>> if position:
        ...     print(f"ISS at {position.latitude}, {position.longitude}")
        >>> client.close()
    """

    def __init__(self, api_url: str):
        """Initialize the ISS API client.

        Args:
            api_url: URL of the ISS position API endpoint
        """
        self.api_url = api_url
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'ISS-Tracker/1.0',
            'Accept': 'application/json'
        })

    def fetch_position(self, max_retries: int = 3) -> Optional[ISSPosition]:
        """Fetch current ISS position from the API.

        Makes HTTP GET request to the API endpoint and parses the response into
        an ISSPosition object. Implements exponential backoff retry logic:
        - 1st retry: 1 second delay
        - 2nd retry: 2 second delay
        - 3rd retry: 4 second delay

        Args:
            max_retries: Maximum number of retry attempts (default: 3)

        Returns:
            ISSPosition object if successful, None if all retries failed or parse error

        Raises:
            Does not raise exceptions - returns None on any error and logs details
        """
        for attempt in range(max_retries):
            try:
                logger.debug(f"Fetching ISS position (attempt {attempt + 1}/{max_retries})")

                response = self.session.get(self.api_url, timeout=10)
                response.raise_for_status()

                data = response.json()

                # Map API response to ISSPosition model
                position = ISSPosition(
                    timestamp=data['timestamp'],
                    satellite_id=data['id'],
                    latitude=data['latitude'],
                    longitude=data['longitude'],
                    altitude_km=data['altitude'],
                    velocity_kmh=data['velocity'],
                    visibility=data.get('visibility')
                )

                logger.info(
                    f"Fetched ISS position: lat={position.latitude:.4f}, "
                    f"lon={position.longitude:.4f}, alt={position.altitude_km:.2f}km"
                )

                return position

            except requests.exceptions.RequestException as e:
                logger.error(f"API request failed (attempt {attempt + 1}/{max_retries}): {e}")

                if attempt < max_retries - 1:
                    # Exponential backoff: 1s, 2s, 4s
                    backoff_seconds = 2 ** attempt
                    logger.info(f"Retrying in {backoff_seconds} seconds...")
                    time.sleep(backoff_seconds)
                else:
                    logger.error("All retry attempts exhausted")

            except (KeyError, ValueError) as e:
                logger.error(f"Failed to parse API response: {e}")
                return None

        return None

    def close(self):
        """Close the HTTP session.

        Releases connection pool resources. Should be called when the client
        is no longer needed, typically during service shutdown.
        """
        self.session.close()
