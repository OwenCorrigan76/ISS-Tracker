# Kubernetes Service Contracts

**Feature**: 002-minikube-strimzi-migration  
**Date**: 2026-05-26  
**Purpose**: Define service endpoints and network contracts for Kubernetes deployment

## Overview

This document specifies the network interface contracts for services running in the Minikube Kubernetes environment. These contracts define how services discover and communicate with each other.

---

## Service Endpoints

### 1. Kafka Bootstrap Service

**Service Name**: `iss-kafka-kafka-bootstrap`  
**Namespace**: `kafka`  
**Type**: ClusterIP (internal only)  
**Owner**: Strimzi Cluster Operator (auto-generated)

**DNS Names**:
- Short (within same namespace): `iss-kafka-kafka-bootstrap`
- Fully qualified: `iss-kafka-kafka-bootstrap.kafka.svc.cluster.local`

**Ports**:
| Port | Protocol | Name | Description |
|------|----------|------|-------------|
| 9092 | TCP | plain | PLAINTEXT Kafka protocol (no TLS) |

**Client Connection String**:
```
iss-kafka-kafka-bootstrap.kafka.svc.cluster.local:9092
```

**Usage**:
- Producer service uses this endpoint for publishing messages
- Consumer service uses this endpoint for consuming messages
- No external access (internal cluster communication only)

**Health Check**:
- TCP socket connection to port 9092
- Kafka API protocol handshake (AdminClient metadata request)

---

### 2. Consumer API Service

**Service Name**: `iss-consumer-api-service`  
**Namespace**: `default`  
**Type**: ClusterIP  
**Owner**: Application deployment

**DNS Names**:
- Short (within default namespace): `iss-consumer-api-service`
- Fully qualified: `iss-consumer-api-service.default.svc.cluster.local`

**Ports**:
| Port | Protocol | Name | Description |
|------|----------|------|-------------|
| 8000 | TCP | http | HTTP and WebSocket traffic |

**Client Connection String**:
```
# Internal cluster access
http://iss-consumer-api-service.default.svc.cluster.local:8000

# External access (via port-forward)
kubectl port-forward service/iss-consumer-api-service 8000:8000
# Then access: http://localhost:8000
```

**Endpoints**:

#### HTTP Endpoints
- `GET /health`: Health check (returns 200 OK when service is running)
- `GET /ready`: Readiness check (returns 200 OK when Kafka connection is established)
- `GET /metrics`: Prometheus metrics (optional, for monitoring)

#### WebSocket Endpoint
- `WS /ws/iss`: WebSocket upgrade for real-time ISS position streaming

**WebSocket Protocol** (unchanged from Docker Compose):

**Connection Handshake**:
```
Client → Server: Upgrade: websocket
Server → Client: 101 Switching Protocols
Server → Client: {"type": "connection_ack", "timestamp": <unix_timestamp>}
```

**Message Format** (Server → Client):
```json
{
  "type": "position_update",
  "timestamp": 1716700800,
  "data": {
    "name": "iss",
    "id": 25544,
    "latitude": 40.7128,
    "longitude": -74.0060,
    "altitude": 408.123,
    "velocity": 27500.5,
    "visibility": "daylight"
  }
}
```

**Frequency**: Messages sent every ~10 seconds (matches Kafka producer polling interval)

**Health Check**:
- HTTP GET /ready returns 200 (used by Kubernetes readiness probe)
- WebSocket connection test: Connect and expect `connection_ack` within 5 seconds

---

### 3. Frontend Service

**Service Name**: `iss-frontend-service`  
**Namespace**: `default`  
**Type**: LoadBalancer  
**Owner**: Application deployment

**DNS Names**:
- Short (within default namespace): `iss-frontend-service`
- Fully qualified: `iss-frontend-service.default.svc.cluster.local`

**Ports**:
| Port | Protocol | Name | Description |
|------|----------|------|-------------|
| 80 | TCP | http | Nginx serving static React app |

**External Access** (Minikube-specific):

**Option 1: Minikube Tunnel** (Recommended)
```bash
# Terminal 1: Start tunnel (requires sudo, runs continuously)
minikube tunnel

# Access at:
http://localhost:3000
```

**Option 2: Minikube Service**
```bash
# Opens browser to frontend automatically
minikube service iss-frontend-service

# Returns URL like:
http://192.168.49.2:31234
```

**Option 3: Port Forward**
```bash
kubectl port-forward service/iss-frontend-service 3000:80

# Access at:
http://localhost:3000
```

**Served Content**:
- `/`: React SPA (Single Page Application)
- `/static/*`: Static assets (CSS, JS, images)
- SPA routes handled by client-side React Router (all routes serve `index.html`)

**Health Check**:
- HTTP GET / returns 200 with HTML content
- Response contains `<div id="root"></div>` (React mount point)

---

## Service Discovery

### DNS Resolution

Kubernetes CoreDNS provides automatic service discovery:

**Within Same Namespace** (default):
```
# Consumer API from frontend pod
http://iss-consumer-api-service:8000/ws/iss
```

**Cross-Namespace** (kafka namespace from default namespace):
```
# Kafka from producer/consumer pods
iss-kafka-kafka-bootstrap.kafka.svc.cluster.local:9092
```

**Fully Qualified Domain Name (FQDN)**:
```
<service-name>.<namespace>.svc.cluster.local
```

### Environment Variable Injection

Kubernetes automatically injects service discovery environment variables for services in the same namespace:

**Example** (in consumer pod):
```bash
ISS_CONSUMER_API_SERVICE_SERVICE_HOST=10.96.123.45
ISS_CONSUMER_API_SERVICE_SERVICE_PORT=8000
```

**Not Recommended**: Use explicit DNS names in ConfigMaps instead (more readable, survives service IP changes)

---

## Network Policies (None)

**Current State**: No NetworkPolicy resources defined

**Implications**:
- All pods can communicate with all other pods in the cluster
- All pods can reach external internet (ISS API polling)
- Acceptable for local development environment
- Future enhancement: Add NetworkPolicy for production-like isolation

---

## Load Balancing

### Internal (ClusterIP)
- **Algorithm**: Round-robin across pods matching service selector
- **Session Affinity**: None (each request may hit different pod)
- **WebSocket Consideration**: Frontend establishes single WebSocket connection, kept alive for session duration (no mid-connection load balancing)

### External (LoadBalancer)
- **Minikube Implementation**: MetalLB or Docker port mapping (driver-dependent)
- **IP Allocation**: Minikube assigns external IP from tunnel or node IP
- **Port Mapping**: Service port 80 → NodePort (e.g., 31234) → Pod port 80

---

## Service Selectors

Services route traffic to pods based on label selectors:

### Kafka Bootstrap Service (Strimzi-managed)
```yaml
selector:
  strimzi.io/cluster: iss-kafka
  strimzi.io/kind: Kafka
  strimzi.io/name: iss-kafka-kafka
```

### Consumer API Service
```yaml
selector:
  app: iss-consumer-api
```

### Frontend Service
```yaml
selector:
  app: iss-frontend
```

**Contract**: Deployments must set matching labels on pod templates for traffic routing to work.

---

## Port Conventions

| Service | Internal Port | External Port | Protocol | Purpose |
|---------|---------------|---------------|----------|---------|
| Kafka Bootstrap | 9092 | N/A (internal only) | TCP | Kafka PLAINTEXT |
| Consumer API | 8000 | 8000 (port-forward) | HTTP/WS | API + WebSocket |
| Frontend | 80 | 3000 (tunnel/service) | HTTP | Static web app |

**Rationale**:
- Internal ports match Docker Compose setup (minimize config changes)
- External ports chosen for developer ergonomics (standard HTTP/3000 for React)

---

## Connection Timeouts and Retries

### Producer → Kafka
- **Initial Connection**: 60 second timeout (Kafka broker may be starting up)
- **Retry Strategy**: Exponential backoff (1s, 2s, 4s, 8s, max 60s)
- **Error Handling**: Log failure, exit pod (Kubernetes restarts with backoff)

### Consumer → Kafka
- **Initial Connection**: 60 second timeout
- **Retry Strategy**: Same as producer
- **Readiness Probe**: Pod not marked Ready until Kafka connection succeeds

### Frontend → Consumer API (WebSocket)
- **Initial Connection**: 10 second timeout
- **Retry Strategy**: Automatic reconnect every 5 seconds (client-side)
- **Error Handling**: Display "Connecting..." status in UI

---

## Contract Versioning

**Version**: 1.0.0 (Initial Kubernetes migration)

**Breaking Changes**:
- Service hostnames changed from Docker Compose names (`kafka:9092`) to Kubernetes DNS names (`iss-kafka-kafka-bootstrap.kafka.svc.cluster.local:9092`)
- External access method changed from direct port mapping to Minikube tunnel/port-forward

**Non-Breaking Changes**:
- Internal service ports unchanged (9092, 8000, 3000)
- WebSocket protocol unchanged
- HTTP endpoints unchanged

**Future Compatibility**:
- Service names and ports will remain stable across Kubernetes deployments
- Migration from Minikube to production K8s will only change external access method (Ingress), not internal contracts
