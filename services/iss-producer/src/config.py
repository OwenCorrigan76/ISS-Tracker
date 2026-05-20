"""Configuration management for ISS Producer service."""

import os
from dotenv import load_dotenv

# Load environment variables from .env file if present
load_dotenv()


class Config:
    """Configuration for ISS Producer service.

    This class centralizes all environment-based configuration for the producer service.
    Configuration values are loaded from environment variables with sensible defaults.

    Environment Variables:
        KAFKA_BOOTSTRAP_SERVERS: Comma-separated list of Kafka broker addresses (default: localhost:9092)
        KAFKA_TOPIC: Name of the Kafka topic for ISS positions (default: iss-positions)
        ISS_API_URL: URL of the ISS position API endpoint (default: wheretheiss.at API)
        POLL_INTERVAL_SECONDS: Seconds between API polling attempts (default: 10)
        LOG_LEVEL: Logging verbosity level (default: INFO)
        KAFKA_ACKS: Producer acknowledgement level (default: all)
        KAFKA_RETRIES: Number of retries for failed sends (default: 3)
        KAFKA_MAX_IN_FLIGHT: Max in-flight requests per connection (default: 1)

    Raises:
        ValueError: If required configuration is missing or invalid
    """

    # Kafka configuration
    KAFKA_BOOTSTRAP_SERVERS = os.getenv('KAFKA_BOOTSTRAP_SERVERS', 'localhost:9092')
    KAFKA_TOPIC = os.getenv('KAFKA_TOPIC', 'iss-positions')

    # ISS API configuration
    ISS_API_URL = os.getenv(
        'ISS_API_URL',
        'https://api.wheretheiss.at/v1/satellites/25544'
    )

    # Polling configuration
    POLL_INTERVAL_SECONDS = int(os.getenv('POLL_INTERVAL_SECONDS', '10'))

    # Logging configuration
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')

    # Kafka producer configuration
    KAFKA_ACKS = os.getenv('KAFKA_ACKS', 'all')
    KAFKA_RETRIES = int(os.getenv('KAFKA_RETRIES', '3'))
    KAFKA_MAX_IN_FLIGHT = int(os.getenv('KAFKA_MAX_IN_FLIGHT', '1'))

    @classmethod
    def validate(cls):
        """Validate required configuration values.

        Checks that all required configuration values are present and valid.
        This method is called automatically on module import.

        Returns:
            bool: True if configuration is valid

        Raises:
            ValueError: If required configuration is missing or invalid
        """
        required = [
            ('KAFKA_BOOTSTRAP_SERVERS', cls.KAFKA_BOOTSTRAP_SERVERS),
            ('KAFKA_TOPIC', cls.KAFKA_TOPIC),
            ('ISS_API_URL', cls.ISS_API_URL),
        ]

        for name, value in required:
            if not value:
                raise ValueError(f"Missing required configuration: {name}")

        if cls.POLL_INTERVAL_SECONDS < 1:
            raise ValueError("POLL_INTERVAL_SECONDS must be at least 1 second")

        return True


# Validate configuration on import
Config.validate()
