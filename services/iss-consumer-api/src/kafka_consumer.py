"""Kafka consumer for ISS position updates."""

import json
import logging
import time
from typing import Optional, Callable
from kafka import KafkaConsumer
from kafka.errors import KafkaError

from .models import PositionUpdate

logger = logging.getLogger(__name__)


class ISSKafkaConsumer:
    """Kafka consumer for ISS position updates.

    This consumer subscribes to the ISS positions topic and processes messages
    through a callback function. Configuration ensures reliable consumption:
    - Consumer group for distributed processing
    - Auto-commit for simple offset management
    - Latest offset reset to avoid processing old data on startup
    - Session timeout and heartbeat for failure detection

    The consumer deserializes Kafka messages and converts them to PositionUpdate
    objects before passing to the callback.

    Attributes:
        topic (str): Kafka topic name to consume from
        consumer (KafkaConsumer): Underlying Kafka consumer instance
        connected (bool): Whether consumer is connected to Kafka

    Examples:
        >>> def handle_update(update: PositionUpdate):
        ...     print(f"Received: {update.position.latitude}")
        >>>
        >>> consumer = ISSKafkaConsumer(
        ...     bootstrap_servers='localhost:9092',
        ...     topic='iss-positions',
        ...     group_id='my-group'
        ... )
        >>> if consumer.connect():
        ...     consumer.consume(handle_update)
    """

    def __init__(
        self,
        bootstrap_servers: str,
        topic: str,
        group_id: str,
        auto_offset_reset: str = 'latest',
        enable_auto_commit: bool = True,
        auto_commit_interval_ms: int = 5000
    ):
        """Initialize the Kafka consumer.

        Args:
            bootstrap_servers: Kafka broker addresses
            topic: Topic name to consume from
            group_id: Consumer group ID
            auto_offset_reset: Where to start reading ('latest' or 'earliest')
            enable_auto_commit: Whether to auto-commit offsets
            auto_commit_interval_ms: Auto-commit interval in milliseconds
        """
        self.topic = topic
        self.consumer = None
        self.connected = False

        # Kafka consumer configuration
        self.config = {
            'bootstrap_servers': bootstrap_servers.split(','),
            'group_id': group_id,
            'key_deserializer': lambda k: json.loads(k.decode('utf-8')) if k else None,
            'value_deserializer': lambda v: json.loads(v.decode('utf-8')),
            'auto_offset_reset': auto_offset_reset,
            'enable_auto_commit': enable_auto_commit,
            'auto_commit_interval_ms': auto_commit_interval_ms,
            'max_poll_records': 10,
            'session_timeout_ms': 10000,
            'heartbeat_interval_ms': 3000,
        }

    def connect(self, max_retries: int = 5) -> bool:
        """Connect to Kafka broker and subscribe to topic.

        Args:
            max_retries: Maximum connection attempts

        Returns:
            True if connected successfully, False otherwise
        """
        for attempt in range(max_retries):
            try:
                logger.info(
                    f"Connecting to Kafka at {self.config['bootstrap_servers']} "
                    f"(attempt {attempt + 1}/{max_retries})"
                )

                self.consumer = KafkaConsumer(**self.config)
                self.consumer.subscribe([self.topic])
                self.connected = True

                logger.info(f"Successfully connected to Kafka and subscribed to topic '{self.topic}'")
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

    def consume(self, callback: Callable[[PositionUpdate], None], poll_timeout_ms: int = 1000):
        """Start consuming messages from Kafka.

        Enters infinite loop polling for messages. For each message:
        1. Deserializes message value
        2. Converts to PositionUpdate object
        3. Calls callback function with the update
        4. Continues to next message (errors don't stop processing)

        The loop continues until KeyboardInterrupt or fatal error occurs.
        Offsets are committed automatically based on auto_commit configuration.

        Args:
            callback: Function to call for each received message
            poll_timeout_ms: Timeout for polling in milliseconds (default: 1000)

        Note:
            This is a blocking call that runs until interrupted or error occurs.
        """
        if not self.connected or not self.consumer:
            logger.error("Not connected to Kafka broker")
            return

        logger.info("Starting message consumption loop")

        try:
            while self.connected:
                # Poll for messages
                messages = self.consumer.poll(timeout_ms=poll_timeout_ms)

                for topic_partition, records in messages.items():
                    for record in records:
                        try:
                            # Parse message to PositionUpdate
                            position_update = PositionUpdate.from_kafka_message(record.value)

                            logger.debug(
                                f"Consumed message from partition {topic_partition.partition} "
                                f"offset {record.offset}"
                            )

                            # Call the callback with the position update
                            callback(position_update)

                        except Exception as e:
                            logger.error(f"Error processing message: {e}", exc_info=True)
                            # Continue processing other messages

        except KeyboardInterrupt:
            logger.info("Received interrupt signal, stopping consumption")
        except Exception as e:
            logger.error(f"Fatal error in consumption loop: {e}", exc_info=True)
        finally:
            self.close()

    def close(self):
        """Close the Kafka consumer."""
        if self.consumer:
            logger.info("Closing Kafka consumer")
            self.consumer.close()
            self.connected = False
