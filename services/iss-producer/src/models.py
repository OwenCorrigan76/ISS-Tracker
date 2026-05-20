"""Pydantic data models for ISS position tracking."""

from datetime import datetime
from typing import Optional
from uuid import uuid4
from pydantic import BaseModel, Field, field_validator


class ISSPosition(BaseModel):
    """Represents a snapshot of the ISS position at a specific moment.

    This model encapsulates all position data for the International Space Station,
    including geographic coordinates, altitude, velocity, and visibility status.
    All fields are validated to ensure they fall within expected ranges.

    Attributes:
        timestamp (datetime): UTC timestamp when position was recorded
        satellite_id (int): NORAD catalog ID (must be 25544 for ISS)
        latitude (float): Latitude in decimal degrees (-90 to 90)
        longitude (float): Longitude in decimal degrees (-180 to 180)
        altitude_km (float): Altitude above Earth's surface in kilometers (>0)
        velocity_kmh (float): Orbital velocity in kilometers per hour (>0)
        visibility (Optional[str]): Current visibility status (daylight, eclipsed, etc.)

    Examples:
        >>> position = ISSPosition(
        ...     timestamp="2026-05-19T14:30:00Z",
        ...     satellite_id=25544,
        ...     latitude=40.7128,
        ...     longitude=-74.0060,
        ...     altitude_km=408.5,
        ...     velocity_kmh=27600.0
        ... )
    """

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

    @field_validator('satellite_id')
    @classmethod
    def validate_satellite_id(cls, v):
        """Ensure satellite ID is ISS (25544)."""
        if v != 25544:
            raise ValueError(f"Invalid satellite ID: {v}. Expected 25544 for ISS.")
        return v

    @field_validator('altitude_km')
    @classmethod
    def validate_altitude(cls, v):
        """Warn if altitude is outside expected ISS range."""
        if v < 400 or v > 430:
            # Log warning but don't reject (ISS orbit can vary)
            import logging
            logging.getLogger(__name__).warning(
                f"ISS altitude {v} km is outside typical range (400-430 km)"
            )
        return v


class PositionUpdate(BaseModel):
    """Represents an event when new ISS position data is available.

    This event wrapper adds metadata around position snapshots to enable proper
    event sourcing, tracing, and auditing in the distributed system.

    Attributes:
        event_id (str): Unique identifier for this event (auto-generated UUID4)
        event_timestamp (datetime): When this event was created (auto-generated)
        position (ISSPosition): The actual ISS position data
        source (str): Service that generated this event ('iss-producer' or 'iss-consumer-api')

    Examples:
        >>> position = ISSPosition(...)
        >>> update = PositionUpdate(position=position, source='iss-producer')
    """

    event_id: str = Field(
        default_factory=lambda: str(uuid4()),
        description="Unique event ID"
    )
    event_timestamp: datetime = Field(
        default_factory=datetime.utcnow,
        description="Event creation time"
    )
    position: ISSPosition = Field(..., description="ISS position data")
    source: str = Field(..., description="Event source service")

    @field_validator('source')
    @classmethod
    def validate_source(cls, v):
        """Validate source field."""
        allowed_sources = ['iss-producer', 'iss-consumer-api']
        if v not in allowed_sources:
            raise ValueError(f"Invalid source: {v}. Must be one of {allowed_sources}")
        return v

    def to_kafka_message(self) -> dict:
        """Convert to Kafka message format.

        Serializes the position update into a dictionary suitable for Kafka message value.
        All datetime fields are converted to ISO 8601 strings with 'Z' UTC marker.

        Returns:
            dict: Message payload with event metadata and position data
        """
        return {
            'event_id': self.event_id,
            'event_timestamp': self.event_timestamp.isoformat() + 'Z',
            'position': {
                'timestamp': self.position.timestamp.isoformat() + 'Z',
                'satellite_id': self.position.satellite_id,
                'latitude': self.position.latitude,
                'longitude': self.position.longitude,
                'altitude_km': self.position.altitude_km,
                'velocity_kmh': self.position.velocity_kmh,
                'visibility': self.position.visibility,
            },
            'source': self.source
        }
