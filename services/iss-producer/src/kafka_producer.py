"""Kafka producer for publishing ISS position updates."""

import json
import logging
import time
from typing import Optional
from kafka import KafkaProducer
from kafka.errors import KafkaError

from .models import PositionUpdate

logger = logging.getLogger(__name__)


class ISSKafkaProducer:
    """Kafka producer for ISS position updates.

    This producer publishes ISS position events to Kafka with guaranteed delivery
    semantics. Configuration ensures exactly-once delivery through:
    - Idempotent writes (enable_idempotence=True)
    - All broker acknowledgments (acks='all')
    - At-most-one in-flight request (max_in_flight_requests_per_connection=1)
    - Automatic retries on transient failures

    Messages are compressed using Snappy for efficient network utilization.

    Attributes:
        topic (str): Kafka topic name for publishing
        producer (KafkaProducer): Underlying Kafka producer instance
        connected (bool): Whether producer is connected to Kafka

    Examples:
        >>> producer = ISSKafkaProducer(
        ...     bootstrap_servers='localhost:9092',
        ...     topic='iss-positions'
        ... )
        >>> if producer.connect():
        ...     update = PositionUpdate(...)
        ...     producer.publish(update)
        >>> producer.close()
    """

    def __init__(
        self,
        bootstrap_servers: str,
        topic: str,
        acks: str = 'all',
        retries: int = 3,
        max_in_flight: int = 1
    ):
        """Initialize the Kafka producer.

        Args:
            bootstrap_servers: Kafka broker addresses
            topic: Topic name to publish to
            acks: Acknowledgement level ('all', '1', '0')
            retries: Number of retries for failed sends
            max_in_flight: Max in-flight requests per connection
        """
        self.topic = topic
        self.producer = None
        self.connected = False

        # Kafka producer configuration
        self.config = {
            'bootstrap_servers': bootstrap_servers.split(','),
            'key_serializer': lambda k: json.dumps(k).encode('utf-8'),
            'value_serializer': lambda v: json.dumps(v).encode('utf-8'),
            'acks': acks,
            'retries': retries,
            'max_in_flight_requests_per_connection': max_in_flight,
            'enable_idempotence': True,
            'compression_type': 'snappy',
        }

    def connect(self, max_retries: int = 5) -> bool:
        """Connect to Kafka broker with retry logic.

        Attempts to establish connection to Kafka brokers with exponential backoff:
        - 1st retry: 1 second delay
        - 2nd retry: 2 seconds delay
        - 3rd retry: 4 seconds delay
        - 4th retry: 8 seconds delay
        - 5th retry: 16 seconds delay

        Args:
            max_retries: Maximum connection attempts (default: 5)

        Returns:
            True if connected successfully, False if all retries exhausted
        """
        for attempt in range(max_retries):
            try:
                logger.info(
                    f"Connecting to Kafka at {self.config['bootstrap_servers']} "
                    f"(attempt {attempt + 1}/{max_retries})"
                )

                self.producer = KafkaProducer(**self.config)
                self.connected = True

                logger.info("Successfully connected to Kafka broker")
                return True

            except KafkaError as e:
                logger.error(f"Failed to connect to Kafka (attempt {attempt + 1}/{max_retries}): {e}")

                if attempt < max_retries - 1:
                    backoff_seconds = 2 ** attempt
                    logger.info(f"Retrying in {backoff_seconds} seconds...")
                    time.sleep(backoff_seconds)
                else:
                    logger.error("All connection attempts exhausted")

        return False

    def publish(self, position_update: PositionUpdate) -> bool:
        """Publish a position update to Kafka.

        Serializes the position update and sends it to Kafka with synchronous
        confirmation. The message key is derived from satellite_id for consistent
        partitioning. A 10-second timeout is enforced on the send operation.

        Args:
            position_update: PositionUpdate object to publish

        Returns:
            True if published successfully with broker acknowledgment,
            False if send failed or producer not connected
        """
        if not self.connected or not self.producer:
            logger.error("Not connected to Kafka broker")
            return False

        try:
            # Create message key (for partitioning)
            key = {'satellite_id': position_update.position.satellite_id}

            # Convert to Kafka message format
            value = position_update.to_kafka_message()

            # Send message
            future = self.producer.send(
                topic=self.topic,
                key=key,
                value=value,
                headers=[('producer.version', b'1.0.0')]
            )

            # Block for synchronous send (with timeout)
            record_metadata = future.get(timeout=10)

            logger.info(
                f"Published to {record_metadata.topic} partition {record_metadata.partition} "
                f"offset {record_metadata.offset}"
            )

            return True

        except KafkaError as e:
            logger.error(f"Failed to publish to Kafka: {e}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error during publish: {e}")
            return False

    def flush(self):
        """Flush pending messages.

        Blocks until all pending messages are sent or timeout occurs.
        Should be called before closing to ensure no messages are lost.
        """
        if self.producer:
            self.producer.flush()

    def close(self):
        """Close the Kafka producer.

        Flushes pending messages and releases all resources.
        Call during graceful shutdown to prevent message loss.
        """
        if self.producer:
            logger.info("Closing Kafka producer")
            self.producer.close()
            self.connected = False
