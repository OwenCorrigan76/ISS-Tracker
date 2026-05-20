# Research & Technology Decisions: ISS Real-Time Tracker

**Feature**: ISS Real-Time Tracker  
**Date**: 2026-05-19  
**Status**: Complete

## Research Questions & Decisions

### 1. ISS Position Data Source

**Decision**: Use Where The ISS At REST API (https://api.wheretheiss.at/v1/satellites/25544)

**Rationale**:
- Free, publicly accessible API with no authentication required
- Returns real-time ISS position data (latitude, longitude, altitude, velocity)
- JSON response format, easy to parse in Python
- Well-documented and reliable service
- Update frequency sufficient for 10-second polling intervals

**API Response Format**:
```json
{
  "name": "iss",
  "id": 25544,
  "latitude": 40.7128,
  "longitude": -74.0060,
  "altitude": 408.123,
  "velocity": 27600.456,
  "visibility": "daylight",
  "footprint": 4543.123,
  "timestamp": 1715270400,
  "daynum": 2459000.5,
  "solar_lat": 20.123,
  "solar_lon": 120.456,
  "units": "kilometers"
}
```

**Rate Limits**: No explicit rate limits documented, but recommended practice is to poll no more frequently than every 5 seconds

**Alternatives Considered**:
- Open Notify API: Less detailed data, similar constraints
- NASA API: Requires API key, more complex authorization
- Space-Track.org: Requires registration, overkill for this use case

### 2. Kafka Distribution Platform

**Decision**: Strimzi Kafka Operator on Kubernetes

**Rationale**:
- Native Kubernetes integration via Custom Resource Definitions (CRDs)
- Declarative configuration matching K8s patterns
- Simplified Kafka cluster management (scaling, upgrades, monitoring)
- Production-ready with minimal operational overhead
- Supports SASL/TLS authentication and encryption out of the box

**Kafka Topic Configuration**:
```yaml
Topic: iss-positions
Partitions: 3
Replication Factor: 3
Retention: 1 hour (3600000 ms)
Cleanup Policy: delete
Compression: snappy
```

**Message Format** (JSON):
```json
{
  "timestamp": "2026-05-19T14:30:00.000Z",
  "satellite_id": 25544,
  "latitude": 40.7128,
  "longitude": -74.0060,
  "altitude_km": 408.123,
  "velocity_kmh": 27600.456
}
```

**Alternatives Considered**:
- Bare Kafka deployment: More operational complexity
- Apache Pulsar: Less mature Kubernetes integration
- Redis Pub/Sub: Not designed for persistent streaming
- RabbitMQ: Not optimized for high-throughput streaming

### 3. Python Kafka Client Library

**Decision**: `kafka-python` library (version 2.0+)

**Rationale**:
- Pure Python implementation, easy to install and debug
- Comprehensive producer/consumer API
- Good documentation and community support
- Supports both sync and async operations
- Compatible with modern Kafka versions (2.x, 3.x)

**Producer Configuration**:
```python
producer = KafkaProducer(
    bootstrap_servers=['kafka-cluster:9092'],
    value_serializer=lambda v: json.dumps(v).encode('utf-8'),
    acks='all',  # Wait for all replicas
    retries=3,
    max_in_flight_requests_per_connection=1  # Ensure ordering
)
```

**Consumer Configuration**:
```python
consumer = KafkaConsumer(
    'iss-positions',
    bootstrap_servers=['kafka-cluster:9092'],
    value_deserializer=lambda m: json.loads(m.decode('utf-8')),
    auto_offset_reset='latest',  # Only process new messages
    enable_auto_commit=True,
    group_id='iss-consumer-group'
)
```

**Alternatives Considered**:
- `confluent-kafka-python`: C-based, better performance but more complex
- `aiokafka`: Async support, but adds complexity for simple use case
- `faust`: Stream processing framework, overkill for this feature

### 4. Real-Time Frontend Communication

**Decision**: WebSocket with native browser WebSocket API

**Rationale**:
- Native browser support (no additional libraries required on client side)
- Full-duplex communication for real-time updates
- Low latency (<100ms for message delivery)
- Efficient for frequent small updates (position coordinates)
- Works well with React component state management

**WebSocket Server**: FastAPI with `fastapi.websockets`

```python
from fastapi import FastAPI, WebSocket
from fastapi.websockets import WebSocketDisconnect

app = FastAPI()

@app.websocket("/ws/iss")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    # Broadcast position updates to connected clients
```

**Client Implementation**:
```javascript
const ws = new WebSocket('ws://localhost:8000/ws/iss');

ws.onmessage = (event) => {
  const position = JSON.parse(event.data);
  updateUIWithPosition(position);
};
```

**Alternatives Considered**:
- Server-Sent Events (SSE): One-way only, sufficient but less flexible
- Long polling: Higher latency and resource usage
- Socket.io: Additional library overhead, not needed for simple use case

### 5. Frontend Framework Choice

**Decision**: React 18+ with Vite build tool

**Rationale**:
- Component-based architecture natural fit for real-time UI updates
- Built-in state management with `useState` and `useEffect` hooks
- Efficient re-rendering for coordinate updates
- Large ecosystem and community support
- Vite provides fast dev server and optimized production builds

**Alternative**: Vanilla JavaScript is also viable for this simple use case

**Key Components**:
- `ISSTracker`: Main container component, manages WebSocket connection
- `CoordinateDisplay`: Displays lat/long with formatting
- `StatusIndicator`: Shows connection status and last update time

**State Management**: React Context API (no Redux needed for simple state)

```javascript
const [position, setPosition] = useState({ lat: 0, lon: 0 });
const [connected, setConnected] = useState(false);

useEffect(() => {
  const ws = new WebSocket('ws://api:8000/ws/iss');
  ws.onmessage = (event) => {
    setPosition(JSON.parse(event.data));
  };
  return () => ws.close();
}, []);
```

**Alternatives Considered**:
- Vue.js: Similar capabilities, less widespread
- Vanilla JS: Simpler but more boilerplate for state management
- Angular: Too heavyweight for this simple UI

### 6. Containerization Strategy

**Decision**: Multi-stage Docker builds with Alpine base images

**Rationale**:
- Minimal image size (<100MB for Python services, <50MB for frontend)
- Reduced attack surface (fewer packages in base image)
- Faster deployment and scaling in Kubernetes
- Multi-stage builds separate build dependencies from runtime

**Python Service Dockerfile Pattern**:
```dockerfile
# Build stage
FROM python:3.11-alpine AS builder
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

# Runtime stage
FROM python:3.11-alpine
WORKDIR /app
COPY --from=builder /root/.local /root/.local
COPY src/ ./src/
ENV PATH=/root/.local/bin:$PATH
CMD ["python", "src/producer.py"]
```

**Frontend Dockerfile Pattern**:
```dockerfile
# Build stage
FROM node:18-alpine AS builder
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

# Runtime stage (Nginx)
FROM nginx:alpine
COPY --from=builder /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
```

**Alternatives Considered**:
- Debian-based images: Larger size (200-500MB), but easier troubleshooting
- Distroless images: Smallest, but harder to debug
- Single-stage builds: Simpler but include build tools in runtime

### 7. Kubernetes Deployment Patterns

**Decision**: Separate Deployments with HorizontalPodAutoscaler

**Producer Service**:
- Deployment with 1 replica (single scheduler to avoid duplicate polling)
- Resource limits: 128Mi memory, 100m CPU
- Liveness probe on `/health` endpoint
- No autoscaling (stateful scheduler)

**Consumer/API Service**:
- Deployment with 2-5 replicas (HPA based on CPU and active WebSocket connections)
- Resource limits: 256Mi memory, 200m CPU
- Readiness probe on `/ready` endpoint
- Autoscaling metric: `avg(CPU) > 70%` OR `avg(active_connections) > 50`

**Frontend Service**:
- Deployment with 2 replicas (static file serving)
- Resource limits: 64Mi memory, 50m CPU
- Nginx reverse proxy configuration
- Ingress with TLS termination

**Service Mesh**: Not required for MVP (adds complexity, revisit if needed)

**Alternatives Considered**:
- StatefulSet for producer: Overkill, Deployment with replica=1 is simpler
- DaemonSet: Not appropriate for this workload
- Single pod with all services: Defeats purpose of microservices

### 8. Local Development Setup

**Decision**: Docker Compose with Strimzi-compatible Kafka container

**Rationale**:
- Matches production Kafka configuration
- Single-command startup for all dependencies
- Hot-reload for development (volume mounts)
- Isolated network for service communication

**docker-compose.yaml structure**:
```yaml
services:
  zookeeper:
    image: quay.io/strimzi/kafka:0.38.0-kafka-3.5.1
    command: [...]
    
  kafka:
    image: quay.io/strimzi/kafka:0.38.0-kafka-3.5.1
    depends_on: [zookeeper]
    
  iss-producer:
    build: ./services/iss-producer
    depends_on: [kafka]
    
  iss-consumer-api:
    build: ./services/iss-consumer-api
    depends_on: [kafka]
    ports: ["8000:8000"]
    
  frontend:
    build: ./frontend
    ports: ["3000:80"]
    depends_on: [iss-consumer-api]
```

**Alternatives Considered**:
- Minikube/Kind with Strimzi: Closer to production but slower iteration
- Kafka in Kubernetes (local): Overkill for development
- Mock Kafka (testcontainers): Useful for tests but not full dev environment

## Technology Stack Summary

| Component | Technology | Version |
|-----------|-----------|---------|
| Backend Language | Python | 3.11+ |
| Kafka Platform | Strimzi Operator | 0.38+ |
| Kafka Broker | Apache Kafka | 3.5+ |
| Python Kafka Client | kafka-python | 2.0+ |
| Web Framework | FastAPI | 0.104+ |
| Frontend Framework | React | 18+ |
| Build Tool | Vite | 5+ |
| Container Runtime | Docker | 24+ |
| Orchestration | Kubernetes | 1.28+ |
| Ingress Controller | Nginx Ingress | 1.9+ |

## Risk Mitigation

### API Reliability
- **Risk**: ISS API downtime or rate limiting
- **Mitigation**: 
  - Implement exponential backoff retry logic
  - Cache last known position for graceful degradation
  - Monitor API response times and error rates

### Kafka Availability
- **Risk**: Kafka cluster failure
- **Mitigation**:
  - Replication factor of 3 for topic
  - Producer retries with idempotent writes
  - Consumer offset management for exactly-once delivery

### WebSocket Connection Management
- **Risk**: Connection drops, browser tab backgrounding
- **Mitigation**:
  - Automatic reconnection with exponential backoff
  - Heartbeat/ping-pong to detect stale connections
  - Server-side connection timeout after 5 minutes of inactivity

### Kubernetes Resource Constraints
- **Risk**: Pod eviction under memory pressure
- **Mitigation**:
  - Set appropriate resource requests and limits
  - Implement graceful shutdown handlers
  - Use PodDisruptionBudget for high availability

## Open Questions

None - all technical decisions have been made based on project requirements and constraints.

## Next Steps

1. Create data model specification (data-model.md)
2. Define API contracts (contracts/)
3. Create quickstart guide (quickstart.md)
4. Generate implementation tasks (tasks.md)
