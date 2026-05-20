# Data Model: ISS Real-Time Tracker

**Feature**: ISS Real-Time Tracker  
**Date**: 2026-05-19  
**Status**: Draft

## Overview

This document defines the data entities and their relationships for the ISS tracking system. The system is event-driven with transient streaming data (no persistent database), so entities represent data structures exchanged between services via Kafka messages and WebSocket connections.

## Core Entities

### 1. ISSPosition

Represents a snapshot of the International Space Station's position at a specific moment in time.

**Purpose**: Primary data entity transmitted through the entire system pipeline (API → Producer → Kafka → Consumer → WebSocket → Frontend)

**Attributes**:

| Field | Type | Required | Description | Validation |
|-------|------|----------|-------------|------------|
| `timestamp` | ISO 8601 string | Yes | UTC timestamp when position was recorded | Must be valid ISO 8601 format |
| `satellite_id` | integer | Yes | NORAD catalog number (always 25544 for ISS) | Must equal 25544 |
| `latitude` | float | Yes | Latitude in decimal degrees | -90.0 to +90.0 |
| `longitude` | float | Yes | Longitude in decimal degrees | -180.0 to +180.0 |
| `altitude_km` | float | Yes | Altitude above Earth's surface in kilometers | > 0, typically 400-420 km |
| `velocity_kmh` | float | Yes | Orbital velocity in kilometers per hour | > 0, typically ~27,600 km/h |
| `visibility` | string | No | ISS visibility status (e.g., "daylight", "eclipsed") | Enum: ["daylight", "eclipsed"] |

**Python Schema** (Pydantic):
```python
from pydantic import BaseModel, Field, validator
from datetime import datetime

class ISSPosition(BaseModel):
    timestamp: datetime = Field(..., description="UTC timestamp of position reading")
    satellite_id: int = Field(25544, const=True, description="NORAD catalog ID")
    latitude: float = Field(..., ge=-90.0, le=90.0, description="Latitude in decimal degrees")
    longitude: float = Field(..., ge=-180.0, le=180.0, description="Longitude in decimal degrees")
    altitude_km: float = Field(..., gt=0, description="Altitude in kilometers")
    velocity_kmh: float = Field(..., gt=0, description="Velocity in km/h")
    visibility: str | None = Field(None, description="Visibility status")
    
    @validator('timestamp', pre=True)
    def parse_timestamp(cls, v):
        if isinstance(v, int):
            return datetime.fromtimestamp(v)
        return v
```

**JSON Example**:
```json
{
  "timestamp": "2026-05-19T14:30:00.000Z",
  "satellite_id": 25544,
  "latitude": 40.7128,
  "longitude": -74.0060,
  "altitude_km": 408.123,
  "velocity_kmh": 27600.456,
  "visibility": "daylight"
}
```

**State Transitions**: None (immutable snapshot)

**Relationships**: None (standalone entity)

---

### 2. PositionUpdate (Event)

Represents an event when new ISS position data is available for distribution to clients.

**Purpose**: Kafka message payload and WebSocket broadcast payload

**Attributes**:

| Field | Type | Required | Description | Validation |
|-------|------|----------|-------------|------------|
| `event_id` | UUID string | Yes | Unique identifier for this update event | Must be valid UUIDv4 |
| `event_timestamp` | ISO 8601 string | Yes | When this event was created (system time) | Must be valid ISO 8601 |
| `position` | ISSPosition | Yes | The position data payload | Must validate against ISSPosition schema |
| `source` | string | Yes | Service that generated this event | Enum: ["iss-producer", "iss-consumer-api"] |

**Python Schema** (Pydantic):
```python
from pydantic import BaseModel, Field
from datetime import datetime
from uuid import uuid4

class PositionUpdate(BaseModel):
    event_id: str = Field(default_factory=lambda: str(uuid4()), description="Unique event ID")
    event_timestamp: datetime = Field(default_factory=datetime.utcnow, description="Event creation time")
    position: ISSPosition = Field(..., description="ISS position data")
    source: str = Field(..., description="Event source service")
```

**JSON Example**:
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

**State Transitions**: None (immutable event)

**Relationships**: Contains one ISSPosition

---

### 3. ConnectionStatus

Represents the health and connectivity status of system components.

**Purpose**: Internal monitoring and UI status indicators

**Attributes**:

| Field | Type | Required | Description | Validation |
|-------|------|----------|-------------|------------|
| `service_name` | string | Yes | Name of the service | Non-empty string |
| `status` | string | Yes | Current status | Enum: ["healthy", "degraded", "unhealthy"] |
| `last_update` | ISO 8601 string | Yes | Last successful operation timestamp | Must be valid ISO 8601 |
| `error_message` | string | No | Error details if unhealthy | Optional |
| `connected_clients` | integer | No | Number of active WebSocket clients (consumer-api only) | >= 0 |

**Python Schema** (Pydantic):
```python
from pydantic import BaseModel, Field
from datetime import datetime
from enum import Enum

class StatusEnum(str, Enum):
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"

class ConnectionStatus(BaseModel):
    service_name: str = Field(..., description="Service identifier")
    status: StatusEnum = Field(..., description="Current health status")
    last_update: datetime = Field(..., description="Last successful operation")
    error_message: str | None = Field(None, description="Error details if unhealthy")
    connected_clients: int | None = Field(None, ge=0, description="Active client count")
```

**JSON Example**:
```json
{
  "service_name": "iss-consumer-api",
  "status": "healthy",
  "last_update": "2026-05-19T14:30:05.000Z",
  "error_message": null,
  "connected_clients": 47
}
```

---

### 4. APIResponse (External)

Represents the raw response from the Where The ISS At API.

**Purpose**: External API contract (read-only, not controlled by our system)

**Attributes**: (Subset we care about)

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `name` | string | Yes | Satellite name ("iss") |
| `id` | integer | Yes | NORAD catalog ID (25544) |
| `latitude` | float | Yes | Latitude in decimal degrees |
| `longitude` | float | Yes | Longitude in decimal degrees |
| `altitude` | float | Yes | Altitude in kilometers |
| `velocity` | float | Yes | Velocity in km/h |
| `timestamp` | integer | Yes | Unix timestamp |
| `visibility` | string | Yes | Visibility status |

**Mapping to ISSPosition**:
```python
def api_response_to_position(api_data: dict) -> ISSPosition:
    return ISSPosition(
        timestamp=datetime.fromtimestamp(api_data['timestamp']),
        satellite_id=api_data['id'],
        latitude=api_data['latitude'],
        longitude=api_data['longitude'],
        altitude_km=api_data['altitude'],
        velocity_kmh=api_data['velocity'],
        visibility=api_data.get('visibility')
    )
```

---

## Data Flow Diagram

```text
┌─────────────────────┐
│  ISS API            │
│  (External)         │
└──────────┬──────────┘
           │ APIResponse (HTTP/JSON)
           ▼
┌─────────────────────┐
│  ISS Producer       │
│  (Python Service)   │
└──────────┬──────────┘
           │ ISSPosition → PositionUpdate (Kafka Message)
           ▼
┌─────────────────────┐
│  Kafka Topic        │
│  "iss-positions"    │
└──────────┬──────────┘
           │ PositionUpdate (Kafka Message)
           ▼
┌─────────────────────┐
│  ISS Consumer/API   │
│  (Python Service)   │
└──────────┬──────────┘
           │ PositionUpdate (WebSocket Message)
           ▼
┌─────────────────────┐
│  Frontend           │
│  (React/Browser)    │
└─────────────────────┘
     Displays: ISSPosition
```

## Data Retention

| Data Type | Retention Period | Storage Location | Rationale |
|-----------|-----------------|------------------|-----------|
| ISSPosition (Kafka) | 1 hour | Kafka topic | Historical data not needed; reduces storage |
| PositionUpdate (Memory) | N/A (transient) | Service memory | Immediately consumed and discarded |
| ConnectionStatus | N/A (transient) | Service memory | Real-time status only |

## Validation Rules

### Cross-Field Validations

1. **ISSPosition.timestamp** must not be in the future (max: current time + 5 seconds tolerance)
2. **PositionUpdate.event_timestamp** must be >= **ISSPosition.timestamp** (event logged after position measured)
3. **ISSPosition.altitude_km** for ISS should be within expected range: 400-430 km (warn if outside, don't reject)

### Data Quality Checks

1. **Duplicate Detection**: If two consecutive ISSPosition messages have identical (latitude, longitude, timestamp), the second is considered a duplicate and should be logged but not rejected
2. **Staleness Check**: If PositionUpdate.event_timestamp is > 30 seconds old when received by frontend, display warning
3. **Coordinate Continuity**: Large jumps in position between updates (> 1000 km) should trigger a warning log (possible API error or satellite ID mismatch)

## Error Handling

### Producer Service
- API fetch failure → Log error, retry with exponential backoff, don't produce invalid message
- Kafka publish failure → Retry 3 times, log persistent failures, continue polling

### Consumer Service
- Kafka consume failure → Reconnect to Kafka, replay from last committed offset
- WebSocket broadcast failure → Remove disconnected client, continue with remaining clients
- Deserialization error → Log malformed message, skip and continue

### Frontend
- WebSocket disconnect → Attempt reconnection every 5 seconds with exponential backoff (max 60 seconds)
- Invalid message received → Log error, ignore message, keep displaying last valid position

## Extensibility Considerations

**Future Enhancements** (not in MVP scope):

1. **Historical Position Tracking**: Add persistent storage (PostgreSQL/TimescaleDB) for position history
2. **Multiple Satellites**: Extend to track other satellites (Hubble, Tiangong), add satellite_id filtering
3. **Prediction Data**: Add predicted orbital path for next N minutes
4. **Ground Visibility**: Add field for current ground visibility (which regions can see ISS)
5. **Pass Predictions**: Add entity for upcoming visible passes at user location

**Schema Versioning**:
- All entities should include implicit `schema_version` field if breaking changes are needed
- Kafka messages can use Avro schema registry for evolution (future)
- Frontend should handle backward-compatible schema changes gracefully

## References

- ISS API Documentation: https://wheretheiss.at/w/developer
- Pydantic Documentation: https://docs.pydantic.dev/
- Kafka Message Format Best Practices: https://kafka.apache.org/documentation/#messages
