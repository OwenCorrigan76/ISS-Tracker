"""Main ISS Consumer/API service - consumes from Kafka and broadcasts via WebSocket."""

import asyncio
import logging
import signal
import sys
import threading
from datetime import datetime

import uvicorn

from .config import Config
from .kafka_consumer import ISSKafkaConsumer
from .websocket_server import app, ws_manager
from .models import PositionUpdate

# Configure logging
logging.basicConfig(
    level=getattr(logging, Config.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)

logger = logging.getLogger(__name__)


class ISSConsumerService:
    """Main service that consumes from Kafka and broadcasts via WebSocket.

    This service orchestrates the complete consumer/API workflow:
    1. Starts WebSocket server on configured host/port
    2. Connects to Kafka and subscribes to ISS positions topic
    3. Consumes messages from Kafka
    4. Broadcasts position updates to all connected WebSocket clients
    5. Handles graceful shutdown on SIGINT/SIGTERM signals

    The service runs two concurrent operations:
    - WebSocket server (uvicorn) in a separate thread with its own event loop
    - Kafka consumer in the main thread with callback to WebSocket manager

    Attributes:
        running (bool): Whether the service is currently running
        kafka_consumer (ISSKafkaConsumer): Consumer for reading from Kafka
        event_loop (asyncio.AbstractEventLoop): Event loop for WebSocket operations
        uvicorn_server (uvicorn.Server): WebSocket server instance

    Examples:
        >>> service = ISSConsumerService()
        >>> service.start()  # Blocks until shutdown signal received
    """

    def __init__(self):
        """Initialize the ISS Consumer/API service."""
        self.running = False
        self.kafka_consumer = ISSKafkaConsumer(
            bootstrap_servers=Config.KAFKA_BOOTSTRAP_SERVERS,
            topic=Config.KAFKA_TOPIC,
            group_id=Config.KAFKA_GROUP_ID,
            auto_offset_reset=Config.KAFKA_AUTO_OFFSET_RESET,
            enable_auto_commit=Config.KAFKA_ENABLE_AUTO_COMMIT,
            auto_commit_interval_ms=Config.KAFKA_AUTO_COMMIT_INTERVAL_MS
        )
        self.event_loop = None
        self.uvicorn_server = None

        # Setup signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

    def _signal_handler(self, signum, frame):
        """Handle shutdown signals gracefully."""
        logger.info(f"Received signal {signum}, shutting down gracefully...")
        self.running = False

    def _handle_position_update(self, position_update: PositionUpdate):
        """Handle a position update from Kafka.

        Callback function invoked by Kafka consumer for each message.
        Schedules async broadcast to WebSocket clients in the WebSocket event loop.

        Args:
            position_update: PositionUpdate received from Kafka

        Note:
            Uses asyncio.run_coroutine_threadsafe to bridge between Kafka consumer
            thread (synchronous) and WebSocket event loop (asynchronous).
        """
        logger.info(
            f"Received position update: lat={position_update.position.latitude:.4f}, "
            f"lon={position_update.position.longitude:.4f}"
        )

        # Broadcast to all WebSocket clients
        if self.event_loop and not self.event_loop.is_closed():
            asyncio.run_coroutine_threadsafe(
                ws_manager.broadcast(position_update),
                self.event_loop
            )

    def _start_websocket_server(self):
        """Start the WebSocket server in a separate thread."""
        logger.info(f"Starting WebSocket server on {Config.WEBSOCKET_HOST}:{Config.WEBSOCKET_PORT}")

        # Create event loop for this thread
        self.event_loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.event_loop)

        # Configure uvicorn
        config = uvicorn.Config(
            app=app,
            host=Config.WEBSOCKET_HOST,
            port=Config.WEBSOCKET_PORT,
            loop="asyncio",
            log_level=Config.LOG_LEVEL.lower()
        )

        self.uvicorn_server = uvicorn.Server(config)

        # Run server
        self.event_loop.run_until_complete(self.uvicorn_server.serve())

    def start(self):
        """Start the consumer/API service."""
        logger.info("Starting ISS Consumer/API Service")
        logger.info(f"Kafka brokers: {Config.KAFKA_BOOTSTRAP_SERVERS}")
        logger.info(f"Kafka topic: {Config.KAFKA_TOPIC}")
        logger.info(f"Kafka group ID: {Config.KAFKA_GROUP_ID}")

        # Connect to Kafka
        if not self.kafka_consumer.connect():
            logger.error("Failed to connect to Kafka, exiting")
            sys.exit(1)

        self.running = True

        # Start WebSocket server in a separate thread
        websocket_thread = threading.Thread(
            target=self._start_websocket_server,
            daemon=True
        )
        websocket_thread.start()

        # Give the WebSocket server time to start
        import time
        time.sleep(2)

        logger.info("Starting Kafka consumption loop")

        # Start consuming from Kafka (blocking call)
        try:
            self.kafka_consumer.consume(
                callback=self._handle_position_update,
                poll_timeout_ms=1000
            )
        except KeyboardInterrupt:
            logger.info("Received interrupt signal")
        except Exception as e:
            logger.error(f"Fatal error in consumer: {e}", exc_info=True)
        finally:
            self.shutdown()

    def shutdown(self):
        """Shutdown the service gracefully."""
        logger.info("Shutting down ISS Consumer/API Service")

        # Stop Kafka consumer
        self.kafka_consumer.close()

        # Stop WebSocket server
        if self.uvicorn_server:
            logger.info("Stopping WebSocket server")
            self.uvicorn_server.should_exit = True

        logger.info("Shutdown complete")


def main():
    """Entry point for the ISS Consumer/API service."""
    try:
        service = ISSConsumerService()
        service.start()
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == '__main__':
    main()
