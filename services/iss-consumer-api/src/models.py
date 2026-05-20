"""Pydantic data models for ISS Consumer/API service."""

from datetime import datetime
from typing import Optional
from enum import Enum
from pydantic import BaseModel, Field, field_validator


class ISSPosition(BaseModel):
    """Represents a snapshot of the ISS position at a specific moment."""

    timestamp: datetime = Field(..., description="UTC timestamp of position reading")
    satellite_id: int = Field(25544, description="NORAD catalog ID")
    latitude: float = Field(..., ge=-90.0, le=90.0, description="Latitude in decimal degrees")
    longitude: float = Field(..., ge=-180.0, le=180.0, description="Longitude in decimal degrees")
    altitude_km: float = Field(..., gt=0, description="Altitude in kilometers")
    velocity_kmh: float = Field(..., gt=0, description="Velocity in km/h")
    visibility: Optional[str] = Field(None, description="Visibility status")

    @field_validator('timestamp', mode='before')
    @classmethod
    def parse_timestamp(cls, v):
        """Parse timestamp from various formats."""
        if isinstance(v, int):
            # Unix timestamp
            return datetime.fromtimestamp(v)
        if isinstance(v, str):
            # ISO 8601 string
            return datetime.fromisoformat(v.replace('Z', '+00:00'))
        return v

    def to_dict(self) -> dict:
        """Convert to dictionary for WebSocket transmission."""
        return {
            'timestamp': self.timestamp.isoformat() + 'Z',
            'satellite_id': self.satellite_id,
            'latitude': self.latitude,
            'longitude': self.longitude,
            'altitude_km': self.altitude_km,
            'velocity_kmh': self.velocity_kmh,
            'visibility': self.visibility,
        }


class PositionUpdate(BaseModel):
    """Represents an event when new ISS position data is available."""

    event_id: str = Field(..., description="Unique event ID")
    event_timestamp: datetime = Field(..., description="Event creation time")
    position: ISSPosition = Field(..., description="ISS position data")
    source: str = Field(..., description="Event source service")

    @field_validator('event_timestamp', mode='before')
    @classmethod
    def parse_event_timestamp(cls, v):
        """Parse event timestamp from various formats."""
        if isinstance(v, str):
            return datetime.fromisoformat(v.replace('Z', '+00:00'))
        return v

    @classmethod
    def from_kafka_message(cls, message: dict) -> 'PositionUpdate':
        """Create PositionUpdate from Kafka message."""
        position_data = message['position']
        return cls(
            event_id=message['event_id'],
            event_timestamp=message['event_timestamp'],
            position=ISSPosition(**position_data),
            source=message['source']
        )


class StatusEnum(str, Enum):
    """Service health status enumeration."""

    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"


class ConnectionStatus(BaseModel):
    """Represents the health and connectivity status of the service."""

    service_name: str = Field(..., description="Service identifier")
    status: StatusEnum = Field(..., description="Current health status")
    last_update: datetime = Field(..., description="Last successful operation")
    error_message: Optional[str] = Field(None, description="Error details if unhealthy")
    connected_clients: Optional[int] = Field(None, ge=0, description="Active client count")

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON response."""
        return {
            'service_name': self.service_name,
            'status': self.status.value,
            'last_update': self.last_update.isoformat() + 'Z',
            'error_message': self.error_message,
            'connected_clients': self.connected_clients,
        }
