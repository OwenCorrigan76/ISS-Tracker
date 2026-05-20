# Kafka Message Contract: ISS Positions Topic

**Version**: 1.0  
**Topic Name**: `iss-positions`  
**Date**: 2026-05-19

## Overview

This contract defines the message format for ISS position updates published to and consumed from the `iss-positions` Kafka topic.

## Topic Configuration

```yaml
Topic Name: iss-positions
Partitions: 3
Replication Factor: 3
Retention Period: 3600000 ms (1 hour)
Cleanup Policy: delete
Compression Type: snappy
Min In-Sync Replicas: 2
```

## Message Schema

### Message Key

**Format**: String (JSON)  
**Purpose**: Partitioning key to ensure ordering

```json
{
  "satellite_id": 25544
}
```

**Key Fields**:
- `satellite_id` (integer, required): NORAD catalog ID of the satellite (always 25544 for ISS)

**Partitioning Strategy**: Messages are partitioned by `satellite_id`. For MVP with single satellite, all messages go to same partition ensuring total ordering.

### Message Value

**Format**: JSON  
**Purpose**: ISS position update event payload

```json
{
  "event_id": "550e8400-e29b-41d4-a716-446655440000",
  "event_timestamp": "2026-05-19T14:30:01.234Z",
  "position": {
    "timestamp": "2026-05-19T14:30:00.000Z",
    "satellite_id": 25544,
    "latitude": 40.7128,
    "longitude": -74.0060,
    "altitude_km": 408.123,
    "velocity_kmh": 27600.456,
    "visibility": "daylight"
  },
  "source": "iss-producer"
}
```

**Value Fields**:

| Field | Type | Required | Description | Validation |
|-------|------|----------|-------------|------------|
| `event_id` | string (UUID) | Yes | Unique event identifier | Valid UUIDv4 format |
| `event_timestamp` | string (ISO 8601) | Yes | Event creation timestamp in UTC | Valid ISO 8601, not in future |
| `position` | object | Yes | ISS position data | See Position Object below |
| `source` | string | Yes | Originating service | Must be "iss-producer" |

**Position Object**:

| Field | Type | Required | Description | Validation |
|-------|------|----------|-------------|------------|
| `timestamp` | string (ISO 8601) | Yes | Position measurement time | Valid ISO 8601, not in future |
| `satellite_id` | integer | Yes | NORAD catalog ID | Must be 25544 |
| `latitude` | number | Yes | Latitude in degrees | -90.0 to +90.0 |
| `longitude` | number | Yes | Longitude in degrees | -180.0 to +180.0 |
| `altitude_km` | number | Yes | Altitude in kilometers | > 0, typically 400-430 |
| `velocity_kmh` | number | Yes | Velocity in km/h | > 0, typically ~27,600 |
| `visibility` | string | No | Visibility status | "daylight" or "eclipsed" or null |

## Message Headers

Optional Kafka message headers for observability:

| Header Key | Type | Description | Example |
|------------|------|-------------|---------|
| `producer.version` | string | Producer service version | "1.0.0" |
| `trace.id` | string | Distributed tracing ID | UUID |

## Producer Contract

### Behavior Guarantees

1. **Ordering**: Messages published in chronological order of position timestamps
2. **Idempotency**: Messages with identical `event_id` are considered duplicates (idempotent producer)
3. **Delivery**: At-least-once delivery semantics (acks=all, retries=3)
4. **Frequency**: One message published every 10 seconds (±1 second tolerance)

### Error Handling

- API fetch failure: Skip publish, retry on next cycle, log warning
- Kafka unavailable: Retry with exponential backoff (max 3 attempts), log error
- Serialization error: Log critical error, skip message, continue

### Python Producer Example

```python
from kafka import KafkaProducer
import json
from datetime import datetime
from uuid import uuid4

producer = KafkaProducer(
    bootstrap_servers=['kafka-cluster:9092'],
    key_serializer=lambda k: json.dumps(k).encode('utf-8'),
    value_serializer=lambda v: json.dumps(v, default=str).encode('utf-8'),
    acks='all',
    retries=3,
    max_in_flight_requests_per_connection=1,
    enable_idempotence=True
)

def publish_position(position_data):
    key = {"satellite_id": position_data['satellite_id']}
    value = {
        "event_id": str(uuid4()),
        "event_timestamp": datetime.utcnow().isoformat() + 'Z',
        "position": position_data,
        "source": "iss-producer"
    }
    
    future = producer.send(
        topic='iss-positions',
        key=key,
        value=value,
        headers=[('producer.version', b'1.0.0')]
    )
    
    # Block for 'synchronous' sends
    record_metadata = future.get(timeout=10)
    return record_metadata
```

## Consumer Contract

### Behavior Guarantees

1. **Consumer Group**: `iss-consumer-group` (for horizontal scaling)
2. **Offset Management**: Auto-commit enabled (every 5 seconds)
3. **Start Position**: Latest messages only (`auto_offset_reset='latest'`)
4. **Processing**: At-least-once processing semantics

### Error Handling

- Deserialization error: Log error, skip message, increment error metric, continue
- Processing error: Log error, commit offset (don't retry), continue
- Kafka disconnect: Automatic reconnection with backoff

### Python Consumer Example

```python
from kafka import KafkaConsumer
import json

consumer = KafkaConsumer(
    'iss-positions',
    bootstrap_servers=['kafka-cluster:9092'],
    group_id='iss-consumer-group',
    key_deserializer=lambda k: json.loads(k.decode('utf-8')),
    value_deserializer=lambda v: json.loads(v.decode('utf-8')),
    auto_offset_reset='latest',
    enable_auto_commit=True,
    auto_commit_interval_ms=5000
)

for message in consumer:
    try:
        position_update = message.value
        # Process and broadcast to WebSocket clients
        await broadcast_to_clients(position_update)
    except Exception as e:
        logger.error(f"Processing error: {e}", exc_info=True)
        # Continue with next message
```

## Monitoring Metrics

### Producer Metrics

- `iss.producer.messages.sent.total` (counter): Total messages published
- `iss.producer.messages.failed.total` (counter): Failed publish attempts
- `iss.producer.publish.latency` (histogram): Time to publish in ms
- `iss.producer.api.fetch.latency` (histogram): ISS API fetch time in ms

### Consumer Metrics

- `iss.consumer.messages.received.total` (counter): Total messages consumed
- `iss.consumer.messages.processed.total` (counter): Successfully processed messages
- `iss.consumer.messages.errors.total` (counter): Processing errors
- `iss.consumer.lag` (gauge): Consumer lag in messages

## Testing

### Contract Tests

Test that producer and consumer correctly serialize/deserialize messages:

```python
import pytest
import json

def test_message_serialization():
    position = {
        "timestamp": "2026-05-19T14:30:00.000Z",
        "satellite_id": 25544,
        "latitude": 40.7128,
        "longitude": -74.0060,
        "altitude_km": 408.123,
        "velocity_kmh": 27600.456,
        "visibility": "daylight"
    }
    
    message = {
        "event_id": "550e8400-e29b-41d4-a716-446655440000",
        "event_timestamp": "2026-05-19T14:30:01.234Z",
        "position": position,
        "source": "iss-producer"
    }
    
    # Serialize
    serialized = json.dumps(message)
    
    # Deserialize
    deserialized = json.loads(serialized)
    
    # Validate
    assert deserialized['position']['satellite_id'] == 25544
    assert -90 <= deserialized['position']['latitude'] <= 90
    assert -180 <= deserialized['position']['longitude'] <= 180
```

## Versioning

**Current Version**: 1.0

**Compatibility Policy**:
- Adding optional fields: Backward compatible (consumers ignore unknown fields)
- Removing fields: Breaking change (requires version bump)
- Changing field types: Breaking change (requires version bump)
- Renaming fields: Breaking change (requires version bump)

**Migration Strategy** (for future breaking changes):
1. Create new topic: `iss-positions-v2`
2. Dual-write to both topics during migration period
3. Migrate consumers incrementally
4. Decommission old topic after full migration

## References

- Kafka Producer/Consumer API: https://kafka-python.readthedocs.io/
- JSON Schema Validation: https://json-schema.org/
- Pydantic Data Models: See `data-model.md`
