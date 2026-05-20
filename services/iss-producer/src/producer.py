"""Main ISS Producer service - polls API and publishes to Kafka."""

import logging
import signal
import sys
import time
from datetime import datetime

from .config import Config
from .iss_client import ISSAPIClient
from .kafka_producer import ISSKafkaProducer
from .models import PositionUpdate

# Configure logging
logging.basicConfig(
    level=getattr(logging, Config.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)

logger = logging.getLogger(__name__)


class ISSProducerService:
    """Main service that polls ISS API and publishes to Kafka.

    This service orchestrates the complete producer workflow:
    1. Polls the ISS API at configured intervals (default: every 10 seconds)
    2. Validates and parses position data
    3. Publishes updates to Kafka topic
    4. Monitors for consecutive failures and attempts reconnection
    5. Handles graceful shutdown on SIGINT/SIGTERM signals

    The service implements circuit-breaker pattern: after 5 consecutive failures,
    it attempts to reconnect to Kafka before continuing.

    Attributes:
        running (bool): Whether the service is currently running
        iss_client (ISSAPIClient): Client for fetching ISS positions
        kafka_producer (ISSKafkaProducer): Producer for publishing to Kafka

    Examples:
        >>> service = ISSProducerService()
        >>> service.start()  # Blocks until shutdown signal received
    """

    def __init__(self):
        """Initialize the ISS Producer service."""
        self.running = False
        self.iss_client = ISSAPIClient(Config.ISS_API_URL)
        self.kafka_producer = ISSKafkaProducer(
            bootstrap_servers=Config.KAFKA_BOOTSTRAP_SERVERS,
            topic=Config.KAFKA_TOPIC,
            acks=Config.KAFKA_ACKS,
            retries=Config.KAFKA_RETRIES,
            max_in_flight=Config.KAFKA_MAX_IN_FLIGHT
        )

        # Setup signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

    def _signal_handler(self, signum, frame):
        """Handle shutdown signals gracefully.

        Args:
            signum: Signal number (SIGINT=2, SIGTERM=15)
            frame: Current stack frame (unused)
        """
        logger.info(f"Received signal {signum}, shutting down gracefully...")
        self.running = False

    def start(self):
        """Start the producer service.

        Initializes connections and enters the main polling loop. The loop continues
        until a shutdown signal is received or too many consecutive failures occur.

        Process flow:
        1. Connect to Kafka (exits on failure)
        2. Enter polling loop:
           - Fetch ISS position from API
           - Publish to Kafka
           - Sleep for configured interval
           - Track consecutive failures
           - Reconnect to Kafka after 5 failures
        3. Shutdown gracefully on exit

        Raises:
            SystemExit: If initial Kafka connection fails
        """
        logger.info("Starting ISS Producer Service")
        logger.info(f"ISS API URL: {Config.ISS_API_URL}")
        logger.info(f"Kafka brokers: {Config.KAFKA_BOOTSTRAP_SERVERS}")
        logger.info(f"Kafka topic: {Config.KAFKA_TOPIC}")
        logger.info(f"Poll interval: {Config.POLL_INTERVAL_SECONDS} seconds")

        # Connect to Kafka
        if not self.kafka_producer.connect():
            logger.error("Failed to connect to Kafka, exiting")
            sys.exit(1)

        self.running = True
        consecutive_failures = 0
        max_consecutive_failures = 5

        logger.info("Starting polling loop")

        while self.running:
            try:
                # Fetch ISS position from API
                position = self.iss_client.fetch_position()

                if position:
                    # Create position update event
                    position_update = PositionUpdate(
                        position=position,
                        source='iss-producer'
                    )

                    # Publish to Kafka
                    if self.kafka_producer.publish(position_update):
                        consecutive_failures = 0
                        logger.debug("Position update published successfully")
                    else:
                        consecutive_failures += 1
                        logger.warning(
                            f"Failed to publish update "
                            f"({consecutive_failures}/{max_consecutive_failures})"
                        )
                else:
                    consecutive_failures += 1
                    logger.warning(
                        f"Failed to fetch position "
                        f"({consecutive_failures}/{max_consecutive_failures})"
                    )

                # Check if we've had too many consecutive failures
                if consecutive_failures >= max_consecutive_failures:
                    logger.error(
                        f"Too many consecutive failures ({consecutive_failures}), "
                        "attempting to reconnect to Kafka..."
                    )
                    self.kafka_producer.close()
                    if not self.kafka_producer.connect():
                        logger.error("Failed to reconnect to Kafka, exiting")
                        break
                    consecutive_failures = 0

                # Sleep until next poll interval
                if self.running:
                    time.sleep(Config.POLL_INTERVAL_SECONDS)

            except Exception as e:
                logger.error(f"Unexpected error in polling loop: {e}", exc_info=True)
                consecutive_failures += 1

                if consecutive_failures >= max_consecutive_failures:
                    logger.error("Too many errors, exiting")
                    break

                time.sleep(Config.POLL_INTERVAL_SECONDS)

        self.shutdown()

    def shutdown(self):
        """Shutdown the service gracefully.

        Performs cleanup in the following order:
        1. Flush pending Kafka messages
        2. Close Kafka producer connection
        3. Close ISS API client HTTP session

        This ensures no messages are lost during shutdown.
        """
        logger.info("Shutting down ISS Producer Service")

        # Flush any pending messages
        self.kafka_producer.flush()

        # Close connections
        self.kafka_producer.close()
        self.iss_client.close()

        logger.info("Shutdown complete")


def main():
    """Entry point for the ISS Producer service."""
    try:
        service = ISSProducerService()
        service.start()
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == '__main__':
    main()
