"""FastAPI health check endpoints for ISS Producer service."""

import logging
from datetime import datetime
from typing import Optional

from fastapi import FastAPI, Response, status
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)

# Create FastAPI app for health endpoints
app = FastAPI(title="ISS Producer Health API", version="1.0.0")

# Shared state for health checks
_kafka_connected = False
_last_successful_publish: Optional[datetime] = None
_last_successful_fetch: Optional[datetime] = None


def update_kafka_status(connected: bool, last_publish: Optional[datetime] = None):
    """Update Kafka connection status.

    Args:
        connected: Whether Kafka is currently connected
        last_publish: Timestamp of last successful publish
    """
    global _kafka_connected, _last_successful_publish
    _kafka_connected = connected
    if last_publish:
        _last_successful_publish = last_publish


def update_api_status(last_fetch: Optional[datetime] = None):
    """Update ISS API status.

    Args:
        last_fetch: Timestamp of last successful API fetch
    """
    global _last_successful_fetch
    if last_fetch:
        _last_successful_fetch = last_fetch


@app.get("/health")
async def health_check():
    """Liveness probe - is the service running?

    Returns:
        200 OK if service is alive
        503 Service Unavailable if critical issues detected
    """
    # Check if Kafka connection is healthy
    kafka_healthy = _kafka_connected

    # Check if we've published recently (within last 60 seconds)
    publish_recent = False
    if _last_successful_publish:
        seconds_since_publish = (datetime.utcnow() - _last_successful_publish).total_seconds()
        publish_recent = seconds_since_publish < 60

    # Service is healthy if Kafka is connected OR we've published recently
    is_healthy = kafka_healthy or publish_recent

    if is_healthy:
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "status": "healthy",
                "service": "iss-producer",
                "timestamp": datetime.utcnow().isoformat() + 'Z'
            }
        )
    else:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "status": "unhealthy",
                "service": "iss-producer",
                "timestamp": datetime.utcnow().isoformat() + 'Z',
                "error": "Kafka consumer not connected and no recent publishes"
            }
        )


@app.get("/ready")
async def readiness_check():
    """Readiness probe - can the service accept traffic?

    Returns:
        200 OK if service is ready
        503 Service Unavailable if not ready
    """
    ready = True
    issues = []

    # Check Kafka connectivity
    if not _kafka_connected:
        ready = False
        issues.append("Kafka not connected")

    # Check ISS API reachability (within last 30 seconds)
    if _last_successful_fetch:
        seconds_since_fetch = (datetime.utcnow() - _last_successful_fetch).total_seconds()
        if seconds_since_fetch > 30:
            ready = False
            issues.append(f"No successful API fetch in {seconds_since_fetch:.0f} seconds")
    else:
        # No fetch yet, but service may still be starting
        issues.append("No API fetch yet (service may be starting)")

    if ready:
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "status": "ready",
                "service": "iss-producer",
                "timestamp": datetime.utcnow().isoformat() + 'Z',
                "dependencies": {
                    "kafka": "connected" if _kafka_connected else "disconnected",
                    "iss_api": "reachable" if _last_successful_fetch else "unknown"
                }
            }
        )
    else:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "status": "not_ready",
                "service": "iss-producer",
                "timestamp": datetime.utcnow().isoformat() + 'Z',
                "dependencies": {
                    "kafka": "connected" if _kafka_connected else "disconnected",
                    "iss_api": "reachable" if _last_successful_fetch else "unknown"
                },
                "reason": "; ".join(issues)
            }
        )


@app.get("/info")
async def service_info():
    """Service metadata and version information.

    Returns:
        Service information
    """
    uptime_seconds = 0
    # In a real implementation, track service start time

    return {
        "service": "iss-producer",
        "version": "1.0.0",
        "build": "dev",
        "environment": "development",
        "timestamp": datetime.utcnow().isoformat() + 'Z',
        "uptime_seconds": uptime_seconds,
        "python_version": "3.11+",
        "dependencies": {
            "kafka-python": "2.0.2",
            "requests": "2.31.0",
            "pydantic": "2.5.0"
        }
    }
