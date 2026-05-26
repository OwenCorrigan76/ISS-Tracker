# ISS Real-Time Tracker

A real-time web application that tracks the International Space Station's position and displays live coordinates updated every 10 seconds.

## Overview

This application fetches ISS position data from the [Where The ISS At API](https://wheretheiss.at/w/developer), distributes updates through Kafka messaging, and displays them on a browser-based dashboard with WebSocket real-time updates.

> **Note**: The backend services were migrated from Python to Java on 2026-05-20 to support Kafka 4.1.1 in KRaft mode. The kafka-python library does not support KRaft consumer groups, so we switched to the official Apache Kafka Java clients.

## Architecture

### System Overview

The ISS Tracker uses an event-driven microservices architecture with Kafka as the central message broker:

```
┌─────────────────┐         ┌─────────────────┐         ┌─────────────────┐
│   ISS API       │         │  Kafka 4.1.1    │         │   Web Browser   │
│ (wheretheiss.at)│         │ (KRaft mode)    │         │   (Frontend)    │
└────────┬────────┘         └────────┬────────┘         └────────┬────────┘
         │                           │                           │
         │ HTTP GET                  │                           │ WebSocket
         │ every 10s                 │                           │ (bidirectional)
         │                           │                           │
         v                           │                           v
┌─────────────────┐         ┌────────▼────────┐         ┌─────────────────┐
│  ISS Producer   │────────>│ iss-positions   │<────────│  ISS Consumer   │
│    (Java)       │ Publish │     Topic       │ Consume │      API        │
│                 │         │  (3 partitions) │         │    (Java)       │
└─────────────────┘         └─────────────────┘         └─────────────────┘
         │                                                       │
         │                                                       │
         v                                                       v
┌─────────────────┐                                   ┌─────────────────┐
│ Health/Ready    │                                   │ Health/Metrics  │
│   :8001         │                                   │ WebSocket :8000 │
└─────────────────┘                                   └─────────────────┘
```

### Data Flow

1. **Producer Loop** (every 10 seconds):
   - ISS Producer polls the ISS API
   - Validates and parses position data
   - Publishes `PositionUpdate` event to Kafka topic

2. **Message Broker**:
   - Kafka stores messages in `iss-positions` topic
   - 3 partitions for parallelism
   - 1-hour retention with gzip compression
   - Replication factor 3 (in production)

3. **Consumer Broadcasting**:
   - ISS Consumer reads from Kafka topic
   - Maintains active WebSocket connections
   - Broadcasts position updates to all connected clients

4. **Frontend Display**:
   - React app connects via WebSocket
   - Receives real-time position updates
   - Displays coordinates with auto-refresh

### Microservices

#### ISS Producer

**Responsibilities**:
- Poll ISS API every 10 seconds
- Transform API responses to domain models
- Publish events to Kafka with exactly-once semantics
- Health check endpoints for Kubernetes probes

**Configuration**:
- Exponential backoff retry (1s, 2s, 4s)
- Idempotent Kafka writes (acks=all, max_in_flight=1)
- Circuit breaker pattern (reconnect after 5 failures)

**Endpoints**:
- `GET /health` - Liveness probe
- `GET /ready` - Readiness probe (checks Kafka + API)
- `GET /info` - Service metadata

#### ISS Consumer/API

**Responsibilities**:
- Consume position updates from Kafka
- Manage WebSocket connections
- Broadcast updates to connected clients
- Expose Prometheus metrics

**Configuration**:
- Consumer group for offset management
- Auto-commit every 5 seconds
- Ping/pong heartbeat (30s interval)
- Connection state tracking

**Endpoints**:
- `GET /health` - Liveness probe
- `GET /ready` - Readiness probe (checks Kafka)
- `GET /metrics` - Prometheus metrics
- `GET /info` - Service metadata
- `WS /ws/iss` - WebSocket endpoint for position updates

#### Frontend

**Responsibilities**:
- Display ISS coordinates and status
- Manage WebSocket connection lifecycle
- Handle reconnection with exponential backoff
- Error boundary for runtime errors

**Features**:
- Real-time coordinate display (4 decimal places)
- Connection status indicator
- Time since last update
- Stale data warning (>30s)
- Automatic reconnection (1s to 60s backoff)

### Tech Stack

- **Backend**: Java 17, Maven 3.9+, Apache Kafka clients 4.1.1, Jetty 11.0.18
- **Frontend**: React 18+, Vite 5+, WebSocket API
- **Message Broker**: Apache Kafka 4.1.1 in KRaft mode (via Strimzi 0.50.0)
- **Containerization**: Docker 24.0+, Eclipse Temurin base images
- **Orchestration**: Kubernetes 1.28+, Horizontal Pod Autoscaler
- **Monitoring**: Prometheus metrics, structured logging

## Quick Start

### Prerequisites

- Docker 24.0+
- Docker Compose 2.20+
- Git 2.30+

### Run Locally

1. Clone the repository:
   ```bash
   git clone <repository-url>
   cd iss-kafka-tracker
   ```

2. Start all services:
   ```bash
   docker-compose up --build
   ```

3. Access the application:
   ```
   http://localhost:3000
   ```

You should see the ISS tracker dashboard with coordinates that update automatically every 10 seconds.

### Stop Services

```bash
docker-compose down
```

For a complete clean slate (remove volumes):
```bash
docker-compose down -v
```

### Run on Kubernetes (Minikube)

For a production-like local development environment with Kubernetes orchestration:

**Prerequisites**:
- Minikube 1.30+
- kubectl 1.28+
- Docker 24.0+

**Quick Start**:
```bash
# 1. Start Minikube cluster
./infrastructure/scripts/minikube-setup.sh

# 2. Install Strimzi Kafka operator
./infrastructure/scripts/strimzi-install.sh

# 3. Deploy full stack
./infrastructure/scripts/deploy-all.sh

# 4. Access the application
minikube service iss-frontend-service
```

**Why Kubernetes?**
- Production-like environment locally
- Declarative infrastructure (GitOps-ready)
- Better resource management and isolation
- Practice Kubernetes skills
- Scales to production without architecture changes

**See**: [Kubernetes Deployment Guide](specs/002-minikube-strimzi-migration/quickstart.md) for complete instructions, troubleshooting, and advanced topics.

**Infrastructure**: See [infrastructure/README.md](infrastructure/README.md) for Kubernetes manifests and scripts.

## Project Structure

```
iss-kafka-tracker/
├── services/
│   ├── iss-producer/         # Kafka producer service
│   │   ├── src/
│   │   │   ├── producer.py   # Main polling loop
│   │   │   ├── iss_client.py # ISS API client
│   │   │   ├── kafka_producer.py # Kafka producer setup
│   │   │   ├── models.py     # Pydantic data models
│   │   │   └── config.py     # Configuration management
│   │   ├── tests/
│   │   ├── Dockerfile
│   │   └── requirements.txt
│   │
│   └── iss-consumer-api/     # Kafka consumer + WebSocket API
│       ├── src/
│       │   ├── consumer.py   # Main consumer loop
│       │   ├── kafka_consumer.py # Kafka consumer setup
│       │   ├── websocket_server.py # FastAPI WebSocket endpoints
│       │   ├── models.py     # Pydantic data models
│       │   └── config.py     # Configuration management
│       ├── tests/
│       ├── Dockerfile
│       └── requirements.txt
│
├── frontend/                 # React SPA
│   ├── src/
│   │   ├── components/       # React components
│   │   ├── services/         # WebSocket client
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── Dockerfile
│   ├── package.json
│   └── vite.config.js
│
├── infrastructure/
│   ├── kafka/                # Strimzi Kafka manifests
│   ├── kubernetes/           # K8s deployment manifests
│   └── docker-compose.yaml   # Local development setup
│
├── specs/                    # Feature specifications
│   └── 001-iss-kafka-tracker/
│       ├── spec.md           # Feature specification
│       ├── plan.md           # Implementation plan
│       ├── data-model.md     # Data entities
│       ├── contracts/        # API contracts
│       ├── research.md       # Technology decisions
│       ├── quickstart.md     # Development guide
│       └── tasks.md          # Implementation tasks
│
└── README.md                 # This file
```

## Development

### Local Development (Without Containers)

#### Producer Service

```bash
cd services/iss-producer-java
mvn clean package
java -jar target/iss-producer-1.0.0.jar
```

#### Consumer/API Service

```bash
cd services/iss-consumer-api-java
mvn clean package
java -jar target/iss-consumer-api-1.0.0.jar
```

#### Frontend

```bash
cd frontend
npm install
npm run dev
```

Access the dev server at http://localhost:5173

### Testing

```bash
# Producer tests
cd services/iss-producer
pytest tests/ -v

# Consumer/API tests
cd services/iss-consumer-api
pytest tests/ -v

# Frontend tests
cd frontend
npm test
```

## Deployment

### Docker Compose (Local Development)

The quickest way to run the entire stack locally:

```bash
# Start all services (Kafka, producer, consumer, frontend)
docker-compose up --build

# Services will be available at:
# - Frontend: http://localhost:3000
# - Consumer API: http://localhost:8000
# - Producer health: http://localhost:8001/health
# - Kafka: localhost:9092

# Stop services
docker-compose down

# Clean restart (removes volumes)
docker-compose down -v && docker-compose up --build
```

**Debugging Tips**:
```bash
# View logs from specific service
docker-compose logs -f iss-producer
docker-compose logs -f iss-consumer-api
docker-compose logs -f frontend

# Check Kafka topic
docker-compose exec kafka kafka-console-consumer.sh \
  --bootstrap-server localhost:9092 \
  --topic iss-positions \
  --from-beginning
```

### Kubernetes (Production)

#### Prerequisites

- Kubernetes cluster (1.28+)
- kubectl configured to access your cluster
- Strimzi Kafka Operator installed
- Nginx Ingress Controller (for ingress)
- Optional: cert-manager for TLS certificates

#### Step-by-Step Deployment

**1. Install Strimzi Operator**

```bash
# Create namespace for Strimzi
kubectl create namespace kafka

# Install Strimzi operator
kubectl create -f 'https://strimzi.io/install/latest?namespace=kafka' -n kafka

# Wait for operator to be ready
kubectl wait --for=condition=ready pod -l name=strimzi-cluster-operator -n kafka --timeout=300s
```

**2. Deploy Kafka Cluster**

```bash
# Deploy Kafka cluster (3 brokers)
kubectl apply -f infrastructure/kafka/kafka-cluster.yaml

# Wait for Kafka to be ready (can take 3-5 minutes)
kubectl wait kafka/iss-tracker-cluster --for=condition=Ready --timeout=300s -n default

# Deploy Kafka topic
kubectl apply -f infrastructure/kafka/kafka-topic.yaml

# Verify topic creation
kubectl get kafkatopic
```

**3. Build and Push Container Images**

```bash
# Build producer image
docker build -t your-registry/iss-producer:latest ./services/iss-producer

# Build consumer-api image
docker build -t your-registry/iss-consumer-api:latest ./services/iss-consumer-api

# Build frontend image
docker build -t your-registry/iss-frontend:latest ./frontend

# Push to registry
docker push your-registry/iss-producer:latest
docker push your-registry/iss-consumer-api:latest
docker push your-registry/iss-frontend:latest
```

**Note**: Update image names in deployment manifests to match your registry.

**4. Deploy Application Services**

```bash
# Deploy configuration
kubectl apply -f infrastructure/kubernetes/configmap.yaml

# Deploy services
kubectl apply -f infrastructure/kubernetes/iss-producer-deployment.yaml
kubectl apply -f infrastructure/kubernetes/iss-consumer-api-deployment.yaml
kubectl apply -f infrastructure/kubernetes/frontend-deployment.yaml

# Deploy HPA for consumer-api autoscaling
kubectl apply -f infrastructure/kubernetes/hpa.yaml

# Deploy ingress
kubectl apply -f infrastructure/kubernetes/ingress.yaml
```

**5. Verify Deployment**

```bash
# Check all pods are running
kubectl get pods

# Expected output (KRaft mode - no Zookeeper):
# iss-tracker-cluster-kafka-0           1/1     Running
# iss-tracker-cluster-kafka-1           1/1     Running
# iss-tracker-cluster-kafka-2           1/1     Running
# iss-producer-xxxxx                    1/1     Running
# iss-consumer-api-xxxxx                1/1     Running
# iss-consumer-api-yyyyy                1/1     Running
# iss-frontend-xxxxx                    1/1     Running
# iss-frontend-yyyyy                    1/1     Running

# Check services
kubectl get svc

# Check HPA status
kubectl get hpa

# View application logs
kubectl logs -f deployment/iss-producer
kubectl logs -f deployment/iss-consumer-api
kubectl logs -f deployment/iss-frontend
```

**6. Access the Application**

Option A: Via Ingress (if configured with domain):
```
https://iss-tracker.example.com
```

Option B: Via Port Forward (for testing):
```bash
kubectl port-forward svc/iss-frontend 3000:80
# Access at http://localhost:3000

kubectl port-forward svc/iss-consumer-api 8000:8000
# WebSocket at ws://localhost:8000/ws/iss
```

#### Deployment Architecture (Kubernetes)

```
┌─────────────────────────────────────────────────────────┐
│                     Ingress Controller                   │
│                 (iss-tracker.example.com)                │
└─────────┬───────────────────────────────────┬───────────┘
          │                                   │
          │ HTTP                              │ WebSocket
          │                                   │
          v                                   v
┌─────────────────┐                 ┌─────────────────────┐
│  Frontend SPA   │                 │ ISS Consumer API    │
│   (2 replicas)  │                 │   (2-5 replicas)    │
│   Nginx:80      │                 │   HPA enabled       │
└─────────────────┘                 └──────────┬──────────┘
                                               │
                                               │ Consume
                                               │
                                    ┌──────────▼──────────┐
                                    │   Kafka Cluster     │
                                    │   (3 brokers)       │
                                    │   iss-positions     │
                                    └──────────▲──────────┘
                                               │
                                               │ Publish
                                               │
                                    ┌──────────┴──────────┐
                                    │   ISS Producer      │
                                    │   (1 replica)       │
                                    │   Polls API :10s    │
                                    └─────────────────────┘
```

**Resource Allocation**:
- **Producer**: 1 replica, 128Mi-256Mi RAM, 100m-200m CPU
- **Consumer/API**: 2-5 replicas (HPA), 256Mi-512Mi RAM, 200m-500m CPU
- **Frontend**: 2 replicas, 64Mi-128Mi RAM, 50m-100m CPU
- **Kafka**: 3 brokers, configured by Strimzi

**Scaling Behavior**:
- Consumer/API autoscales based on CPU (>70%) and memory (>80%)
- Scale-up: Immediate (double pods or +2, whichever is larger)
- Scale-down: 5-minute stabilization window (max 50% or -1 pod)

#### Troubleshooting

**Pods Not Starting**:
```bash
kubectl describe pod <pod-name>
kubectl logs <pod-name>
```

**Kafka Connection Issues**:
```bash
# Check Kafka cluster status
kubectl get kafka

# Check Kafka broker logs
kubectl logs -l strimzi.io/name=iss-tracker-cluster-kafka -n default
```

**WebSocket Connection Failures**:
```bash
# Check ingress configuration
kubectl describe ingress iss-tracker-ingress

# Verify WebSocket annotations present
kubectl get ingress iss-tracker-ingress -o yaml | grep websocket
```

See `infrastructure/README.md` for comprehensive deployment guide with monitoring, security, and production considerations.

## API Contracts

- **Kafka Messages**: `specs/001-iss-kafka-tracker/contracts/kafka-messages.md`
- **WebSocket Protocol**: `specs/001-iss-kafka-tracker/contracts/websocket-api.md`
- **REST API (Health/Metrics)**: `specs/001-iss-kafka-tracker/contracts/rest-api.md`

## Features

### Core Functionality (Phase 1-3) ✅

- ✅ Real-time ISS position tracking
- ✅ Automatic updates every 10 seconds
- ✅ WebSocket-based live dashboard
- ✅ Kafka message broker for event distribution
- ✅ Microservices architecture (producer, consumer, frontend)
- ✅ Docker Compose local development
- ✅ Exponential backoff retry logic
- ✅ Connection state management
- ✅ Responsive UI with status indicators

### Reliability & Operations (Phase 4) ✅

- ✅ Health check endpoints (`/health`, `/ready`)
- ✅ Prometheus metrics exposition (`/metrics`)
- ✅ Kubernetes deployment manifests
- ✅ Horizontal Pod Autoscaler (HPA) for consumer-api
- ✅ Graceful shutdown handlers (SIGINT/SIGTERM)
- ✅ Structured logging with context
- ✅ Error boundary for frontend runtime errors
- ✅ Ingress configuration with WebSocket support
- ✅ Liveness and readiness probes
- ✅ Resource limits and requests

### Quality & Testing (Phase 5)

- ✅ Comprehensive Javadoc (Java) and JSDoc (JavaScript)
- ✅ Unit tests for ISS API client
- ✅ Contract tests for WebSocket protocol
- ⏳ Performance testing (<2 second end-to-end latency)
- ⏳ Load testing (100+ concurrent WebSocket connections)
- ⏳ Security review (secrets, input sanitization)

### Future Enhancements

- Persistent storage for historical position data
- Grafana dashboards for metrics visualization
- Alerting rules for system failures
- Rate limiting for API and WebSocket endpoints
- Geographic visualization (map display)

## Monitoring

### Health Endpoints

- Producer: `http://localhost:8001/health`, `http://localhost:8001/ready`
- Consumer/API: `http://localhost:8000/health`, `http://localhost:8000/ready`

### Metrics

- Prometheus: `http://localhost:8000/metrics`

## Contributing

1. Create a feature branch following the pattern: `###-feature-name`
2. Implement changes following the specification in `specs/`
3. Add tests for new functionality
4. Submit a pull request

## License

[Add license information]

## References

- ISS API Documentation: https://wheretheiss.at/w/developer
- Strimzi Kafka Operator: https://strimzi.io/
- FastAPI: https://fastapi.tiangolo.com/
- React: https://react.dev/
