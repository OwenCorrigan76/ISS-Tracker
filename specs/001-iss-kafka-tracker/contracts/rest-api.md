# REST API Contract: Health and Monitoring Endpoints

**Version**: 1.0  
**Base URL**: `http://[host]:[port]`  
**Date**: 2026-05-19

## Overview

This contract defines REST API endpoints for health checks, readiness probes, and monitoring. These endpoints are used by Kubernetes for liveness/readiness probes and by operators for system monitoring.

## Endpoints

### 1. Health Check (Liveness Probe)

**Endpoint**: `GET /health`  
**Purpose**: Indicates whether the service is alive and running  
**Used By**: Kubernetes liveness probe

#### Request

```http
GET /health HTTP/1.1
Host: localhost:8000
```

#### Response (Healthy)

**Status**: `200 OK`  
**Content-Type**: `application/json`

```json
{
  "status": "healthy",
  "service": "iss-consumer-api",
  "timestamp": "2026-05-19T14:30:00.000Z"
}
```

#### Response (Unhealthy)

**Status**: `503 Service Unavailable`  
**Content-Type**: `application/json`

```json
{
  "status": "unhealthy",
  "service": "iss-consumer-api",
  "timestamp": "2026-05-19T14:30:00.000Z",
  "error": "Kafka consumer not connected"
}
```

#### Health Criteria

**Producer Service**:
- Process is running
- Can reach Kafka broker (last successful publish within 60 seconds)

**Consumer/API Service**:
- Process is running
- Kafka consumer is connected and consuming messages

**Frontend Service**:
- Nginx process is running
- Can serve static files

---

### 2. Readiness Check

**Endpoint**: `GET /ready`  
**Purpose**: Indicates whether the service is ready to accept traffic  
**Used By**: Kubernetes readiness probe, load balancers

#### Request

```http
GET /ready HTTP/1.1
Host: localhost:8000
```

#### Response (Ready)

**Status**: `200 OK`  
**Content-Type**: `application/json`

```json
{
  "status": "ready",
  "service": "iss-consumer-api",
  "timestamp": "2026-05-19T14:30:00.000Z",
  "dependencies": {
    "kafka": "connected",
    "websocket_server": "running"
  }
}
```

#### Response (Not Ready)

**Status**: `503 Service Unavailable`  
**Content-Type**: `application/json`

```json
{
  "status": "not_ready",
  "service": "iss-consumer-api",
  "timestamp": "2026-05-19T14:30:00.000Z",
  "dependencies": {
    "kafka": "disconnected",
    "websocket_server": "running"
  },
  "reason": "Kafka consumer lag exceeds threshold"
}
```

#### Readiness Criteria

**Producer Service**:
- Kafka broker reachable
- ISS API reachable (last successful fetch within 30 seconds)
- No critical errors in last 5 minutes

**Consumer/API Service**:
- Kafka consumer connected with lag < 10 messages
- WebSocket server accepting connections
- At least 1 successful message processed

**Frontend Service**:
- Nginx configured correctly
- Static files accessible

---

### 3. Metrics (Prometheus Format)

**Endpoint**: `GET /metrics`  
**Purpose**: Expose metrics in Prometheus format for monitoring  
**Used By**: Prometheus scraper

#### Request

```http
GET /metrics HTTP/1.1
Host: localhost:8000
```

#### Response

**Status**: `200 OK`  
**Content-Type**: `text/plain; version=0.0.4`

```text
# HELP iss_producer_messages_sent_total Total messages published to Kafka
# TYPE iss_producer_messages_sent_total counter
iss_producer_messages_sent_total 1234

# HELP iss_producer_api_fetch_duration_seconds ISS API fetch duration
# TYPE iss_producer_api_fetch_duration_seconds histogram
iss_producer_api_fetch_duration_seconds_bucket{le="0.1"} 1000
iss_producer_api_fetch_duration_seconds_bucket{le="0.5"} 1200
iss_producer_api_fetch_duration_seconds_bucket{le="1.0"} 1234
iss_producer_api_fetch_duration_seconds_bucket{le="+Inf"} 1234
iss_producer_api_fetch_duration_seconds_sum 456.789
iss_producer_api_fetch_duration_seconds_count 1234

# HELP iss_consumer_messages_received_total Total messages consumed from Kafka
# TYPE iss_consumer_messages_received_total counter
iss_consumer_messages_received_total 1230

# HELP iss_websocket_connections_active Current active WebSocket connections
# TYPE iss_websocket_connections_active gauge
iss_websocket_connections_active 47
```

#### Metrics Provided

**Producer Service**:
- `iss_producer_messages_sent_total`: Counter of messages published
- `iss_producer_messages_failed_total`: Counter of failed publishes
- `iss_producer_api_fetch_duration_seconds`: Histogram of API fetch times
- `iss_producer_api_fetch_errors_total`: Counter of API fetch errors

**Consumer/API Service**:
- `iss_consumer_messages_received_total`: Counter of messages consumed
- `iss_consumer_messages_processed_total`: Counter of successfully processed messages
- `iss_consumer_lag`: Gauge of consumer lag in messages
- `iss_websocket_connections_active`: Gauge of active WebSocket clients
- `iss_websocket_connections_total`: Counter of total connections established
- `iss_websocket_messages_sent_total`: Counter of messages sent to clients

---

### 4. Service Info

**Endpoint**: `GET /info`  
**Purpose**: Service metadata and version information  
**Used By**: Operators, debugging

#### Request

```http
GET /info HTTP/1.1
Host: localhost:8000
```

#### Response

**Status**: `200 OK`  
**Content-Type**: `application/json`

```json
{
  "service": "iss-consumer-api",
  "version": "1.0.0",
  "build": "a1b2c3d",
  "environment": "production",
  "startup_time": "2026-05-19T10:00:00.000Z",
  "uptime_seconds": 16200,
  "python_version": "3.11.5",
  "dependencies": {
    "kafka-python": "2.0.2",
    "fastapi": "0.104.1"
  }
}
```

---

## Error Responses

### 404 Not Found

Requested endpoint does not exist.

```json
{
  "detail": "Not Found"
}
```

### 500 Internal Server Error

Unexpected server error.

```json
{
  "detail": "Internal Server Error",
  "timestamp": "2026-05-19T14:30:00.000Z"
}
```

---

## Implementation Examples

### FastAPI Implementation (Consumer/API Service)

```python
from fastapi import FastAPI, Response, status
from fastapi.responses import JSONResponse, PlainTextResponse
from datetime import datetime
from prometheus_client import Counter, Gauge, Histogram, generate_latest, CONTENT_TYPE_LATEST
import time

app = FastAPI()

# Prometheus metrics
messages_received = Counter('iss_consumer_messages_received_total', 'Total messages consumed')
connections_active = Gauge('iss_websocket_connections_active', 'Active WebSocket connections')
consumer_lag = Gauge('iss_consumer_lag', 'Consumer lag in messages')

# Service state
service_start_time = datetime.utcnow()
kafka_connected = False
last_message_time = None

@app.get("/health")
async def health_check():
    """Liveness probe - is the service running?"""
    global kafka_connected
    
    if kafka_connected:
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "status": "healthy",
                "service": "iss-consumer-api",
                "timestamp": datetime.utcnow().isoformat() + 'Z'
            }
        )
    else:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "status": "unhealthy",
                "service": "iss-consumer-api",
                "timestamp": datetime.utcnow().isoformat() + 'Z',
                "error": "Kafka consumer not connected"
            }
        )

@app.get("/ready")
async def readiness_check():
    """Readiness probe - can the service accept traffic?"""
    global kafka_connected, last_message_time
    
    # Check if we've processed a message recently
    if last_message_time:
        seconds_since_last_message = (datetime.utcnow() - last_message_time).total_seconds()
        if seconds_since_last_message > 60:
            return JSONResponse(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                content={
                    "status": "not_ready",
                    "service": "iss-consumer-api",
                    "timestamp": datetime.utcnow().isoformat() + 'Z',
                    "reason": f"No messages processed in {seconds_since_last_message:.0f} seconds"
                }
            )
    
    if kafka_connected:
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "status": "ready",
                "service": "iss-consumer-api",
                "timestamp": datetime.utcnow().isoformat() + 'Z',
                "dependencies": {
                    "kafka": "connected",
                    "websocket_server": "running"
                }
            }
        )
    else:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "status": "not_ready",
                "service": "iss-consumer-api",
                "timestamp": datetime.utcnow().isoformat() + 'Z',
                "dependencies": {
                    "kafka": "disconnected",
                    "websocket_server": "running"
                },
                "reason": "Kafka consumer not connected"
            }
        )

@app.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint"""
    return Response(
        content=generate_latest(),
        media_type=CONTENT_TYPE_LATEST
    )

@app.get("/info")
async def service_info():
    """Service metadata and version information"""
    uptime = (datetime.utcnow() - service_start_time).total_seconds()
    
    return {
        "service": "iss-consumer-api",
        "version": "1.0.0",
        "build": "dev",
        "environment": "development",
        "startup_time": service_start_time.isoformat() + 'Z',
        "uptime_seconds": int(uptime),
        "python_version": "3.11.5",
        "dependencies": {
            "kafka-python": "2.0.2",
            "fastapi": "0.104.1"
        }
    }
```

---

## Kubernetes Integration

### Liveness Probe Configuration

```yaml
livenessProbe:
  httpGet:
    path: /health
    port: 8000
  initialDelaySeconds: 30
  periodSeconds: 10
  timeoutSeconds: 5
  failureThreshold: 3
```

### Readiness Probe Configuration

```yaml
readinessProbe:
  httpGet:
    path: /ready
    port: 8000
  initialDelaySeconds: 10
  periodSeconds: 5
  timeoutSeconds: 3
  failureThreshold: 2
```

### Prometheus ServiceMonitor

```yaml
apiVersion: monitoring.coreos.com/v1
kind: ServiceMonitor
metadata:
  name: iss-tracker-metrics
spec:
  selector:
    matchLabels:
      app: iss-consumer-api
  endpoints:
  - port: http
    path: /metrics
    interval: 15s
```

---

## Security

### Endpoint Access

- Health/Ready endpoints: No authentication (used by K8s)
- Metrics endpoint: Internal network only (cluster-local)
- Info endpoint: Optional authentication (may contain sensitive version info)

### Rate Limiting

- Health/Ready: No rate limiting (K8s probes)
- Metrics: 1 request per second per client
- Info: 10 requests per minute per client

---

## Testing

### Health Check Test

```python
from fastapi.testclient import TestClient
from app import app

client = TestClient(app)

def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data['status'] == 'healthy'
    assert 'timestamp' in data
```

### Readiness Check Test

```python
def test_readiness_endpoint():
    response = client.get("/ready")
    assert response.status_code in [200, 503]  # Either ready or not
    data = response.json()
    assert 'status' in data
    assert 'dependencies' in data
```

---

## Versioning

**Current Version**: 1.0

**Compatibility**:
- Adding new fields: Backward compatible
- Changing response structure: Breaking change (version bump required)
- New endpoints: Non-breaking

---

## References

- Kubernetes Liveness/Readiness Probes: https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/
- Prometheus Metrics Format: https://prometheus.io/docs/instrumenting/exposition_formats/
- FastAPI: https://fastapi.tiangolo.com/
