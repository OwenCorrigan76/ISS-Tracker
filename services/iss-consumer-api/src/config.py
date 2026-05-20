"""Configuration management for ISS Consumer/API service."""

import os
from dotenv import load_dotenv

# Load environment variables from .env file if present
load_dotenv()


class Config:
    """Configuration for ISS Consumer/API service.

    This class centralizes all environment-based configuration for the consumer/API service.
    Configuration values are loaded from environment variables with sensible defaults.

    Environment Variables:
        KAFKA_BOOTSTRAP_SERVERS: Comma-separated list of Kafka broker addresses (default: localhost:9092)
        KAFKA_TOPIC: Name of the Kafka topic to consume from (default: iss-positions)
        KAFKA_GROUP_ID: Consumer group ID for offset management (default: iss-consumer-group)
        WEBSOCKET_HOST: Host address for WebSocket server (default: 0.0.0.0)
        WEBSOCKET_PORT: Port for WebSocket server (default: 8000)
        LOG_LEVEL: Logging verbosity level (default: INFO)
        KAFKA_AUTO_OFFSET_RESET: Where to start consuming ('latest' or 'earliest', default: latest)
        KAFKA_ENABLE_AUTO_COMMIT: Whether to auto-commit offsets (default: true)
        KAFKA_AUTO_COMMIT_INTERVAL_MS: Auto-commit interval in milliseconds (default: 5000)
        PING_INTERVAL_SECONDS: WebSocket ping interval (default: 30)
        PING_TIMEOUT_SECONDS: WebSocket ping timeout (default: 5)

    Raises:
        ValueError: If required configuration is missing or invalid
    """

    # Kafka configuration
    KAFKA_BOOTSTRAP_SERVERS = os.getenv('KAFKA_BOOTSTRAP_SERVERS', 'localhost:9092')
    KAFKA_TOPIC = os.getenv('KAFKA_TOPIC', 'iss-positions')
    KAFKA_GROUP_ID = os.getenv('KAFKA_GROUP_ID', 'iss-consumer-group')

    # WebSocket server configuration
    WEBSOCKET_HOST = os.getenv('WEBSOCKET_HOST', '0.0.0.0')
    WEBSOCKET_PORT = int(os.getenv('WEBSOCKET_PORT', '8000'))

    # Logging configuration
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')

    # Kafka consumer configuration
    KAFKA_AUTO_OFFSET_RESET = os.getenv('KAFKA_AUTO_OFFSET_RESET', 'latest')
    KAFKA_ENABLE_AUTO_COMMIT = os.getenv('KAFKA_ENABLE_AUTO_COMMIT', 'true').lower() == 'true'
    KAFKA_AUTO_COMMIT_INTERVAL_MS = int(os.getenv('KAFKA_AUTO_COMMIT_INTERVAL_MS', '5000'))

    # WebSocket configuration
    PING_INTERVAL_SECONDS = int(os.getenv('PING_INTERVAL_SECONDS', '30'))
    PING_TIMEOUT_SECONDS = int(os.getenv('PING_TIMEOUT_SECONDS', '5'))

    @classmethod
    def validate(cls):
        """Validate required configuration values."""
        required = [
            ('KAFKA_BOOTSTRAP_SERVERS', cls.KAFKA_BOOTSTRAP_SERVERS),
            ('KAFKA_TOPIC', cls.KAFKA_TOPIC),
            ('KAFKA_GROUP_ID', cls.KAFKA_GROUP_ID),
        ]

        for name, value in required:
            if not value:
                raise ValueError(f"Missing required configuration: {name}")

        if cls.WEBSOCKET_PORT < 1 or cls.WEBSOCKET_PORT > 65535:
            raise ValueError("WEBSOCKET_PORT must be between 1 and 65535")

        if cls.PING_INTERVAL_SECONDS < 1:
            raise ValueError("PING_INTERVAL_SECONDS must be at least 1 second")

        return True


# Validate configuration on import
Config.validate()
