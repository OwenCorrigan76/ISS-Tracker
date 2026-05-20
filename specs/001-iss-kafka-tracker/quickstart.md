# Quickstart Guide: ISS Real-Time Tracker

**Feature**: ISS Real-Time Tracker  
**Date**: 2026-05-19  
**Audience**: Developers

## Overview

This guide will help you set up and run the ISS Real-Time Tracker locally for development and testing. The complete stack runs in Docker containers orchestrated by Docker Compose.

## Prerequisites

### Required Software

| Tool | Minimum Version | Purpose | Installation |
|------|-----------------|---------|--------------|
| Docker | 24.0+ | Container runtime | https://docs.docker.com/get-docker/ |
| Docker Compose | 2.20+ | Multi-container orchestration | Included with Docker Desktop |
| Git | 2.30+ | Version control | https://git-scm.com/downloads |

### Optional Tools

| Tool | Purpose | Installation |
|------|---------|--------------|
| Python 3.11+ | Local development without containers | https://www.python.org/downloads/ |
| Node.js 18+ | Frontend development | https://nodejs.org/ |
| kafkacat/kcat | Kafka message inspection | `brew install kcat` (macOS) |

### System Requirements

- **RAM**: 4GB minimum, 8GB recommended
- **Disk**: 2GB free space
- **Network**: Internet access for API calls and Docker image pulls

---

## Quick Start (5 minutes)

### 1. Clone Repository

```bash
# Clone the repository
git clone <repository-url>
cd iss-kafka-tracker

# Checkout feature branch
git checkout 001-iss-kafka-tracker
```

### 2. Start All Services

```bash
# Start entire stack with Docker Compose
docker-compose up --build

# Or run in detached mode
docker-compose up -d --build
```

**What This Does**:
- Starts Zookeeper and Kafka broker
- Starts ISS Producer service (polls API every 10 seconds)
- Starts ISS Consumer/API service (WebSocket server)
- Starts Frontend service (React app on Nginx)

### 3. Access the Application

Open your browser and navigate to:

```
http://localhost:3000
```

You should see the ISS tracker dashboard with live position updates every 10 seconds.

### 4. Verify Services

Check that all services are running:

```bash
# View service status
docker-compose ps

# Expected output:
# NAME                STATUS              PORTS
# zookeeper           Up                  2181/tcp
# kafka               Up                  9092/tcp
# iss-producer        Up                  
# iss-consumer-api    Up                  8000/tcp
# frontend            Up                  0.0.0.0:3000->80/tcp
```

### 5. View Logs

```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f iss-producer
docker-compose logs -f iss-consumer-api
docker-compose logs -f frontend
```

### 6. Stop Services

```bash
# Stop all services
docker-compose down

# Stop and remove volumes (clean slate)
docker-compose down -v
```

---

## Development Workflows

### Frontend Development (Hot Reload)

For faster frontend development with hot module replacement:

```bash
# Navigate to frontend directory
cd frontend

# Install dependencies
npm install

# Start dev server (points to backend on localhost:8000)
npm run dev

# Frontend now available at http://localhost:5173
```

**Environment Variables** (`.env.local`):
```env
VITE_WS_URL=ws://localhost:8000/ws/iss
```

### Backend Development (Python)

#### Producer Service

```bash
cd services/iss-producer

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set environment variables
export KAFKA_BOOTSTRAP_SERVERS=localhost:9092
export ISS_API_URL=https://api.wheretheiss.at/v1/satellites/25544
export POLL_INTERVAL_SECONDS=10

# Run producer
python src/producer.py
```

#### Consumer/API Service

```bash
cd services/iss-consumer-api

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Set environment variables
export KAFKA_BOOTSTRAP_SERVERS=localhost:9092
export KAFKA_TOPIC=iss-positions
export KAFKA_GROUP_ID=iss-consumer-group

# Run consumer/API
python src/consumer.py
```

---

## Testing Workflows

### Manual Testing

#### 1. Test ISS API Directly

```bash
curl https://api.wheretheiss.at/v1/satellites/25544 | jq
```

Expected output:
```json
{
  "name": "iss",
  "id": 25544,
  "latitude": 40.7128,
  "longitude": -74.0060,
  "altitude": 408.123,
  ...
}
```

#### 2. Test Kafka Message Flow

Using `kcat` (kafkacat):

```bash
# Consume messages from topic
kcat -b localhost:9092 -t iss-positions -C -f 'Key: %k\nValue: %s\n---\n'

# You should see position updates every 10 seconds
```

#### 3. Test WebSocket Connection

Using `wscat`:

```bash
# Install wscat
npm install -g wscat

# Connect to WebSocket
wscat -c ws://localhost:8000/ws/iss

# You should receive:
# 1. connection_ack message immediately
# 2. position_update messages every 10 seconds
```

#### 4. Test Health Endpoints

```bash
# Producer health
curl http://localhost:8001/health | jq

# Consumer/API health
curl http://localhost:8000/health | jq

# Consumer/API readiness
curl http://localhost:8000/ready | jq

# Metrics (Prometheus format)
curl http://localhost:8000/metrics
```

### Automated Testing

#### Run Unit Tests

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

#### Run Integration Tests

```bash
# Ensure services are running
docker-compose up -d

# Run integration test suite
pytest tests/integration/ -v

# Expected: Tests verify end-to-end message flow
```

#### Run Contract Tests

```bash
# Test Kafka message schema
pytest tests/contract/test_kafka_messages.py

# Test WebSocket protocol
pytest tests/contract/test_websocket_api.py
```

---

## Troubleshooting

### Common Issues

#### 1. Kafka Broker Not Ready

**Symptom**: Producer fails with "NoBrokersAvailable"

**Solution**:
```bash
# Wait for Kafka to fully start (can take 30-60 seconds)
docker-compose logs kafka | grep "started"

# Restart producer after Kafka is ready
docker-compose restart iss-producer
```

#### 2. ISS API Rate Limiting

**Symptom**: Producer logs "429 Too Many Requests"

**Solution**:
```bash
# Increase poll interval in docker-compose.yml
environment:
  POLL_INTERVAL_SECONDS: 15  # Instead of 10
```

#### 3. Frontend Can't Connect to WebSocket

**Symptom**: Browser console shows "WebSocket connection failed"

**Solution**:
```bash
# Check if consumer/API is running
curl http://localhost:8000/health

# Check WebSocket endpoint
wscat -c ws://localhost:8000/ws/iss

# Verify CORS settings in consumer/API
```

#### 4. Port Already in Use

**Symptom**: `docker-compose up` fails with "port is already allocated"

**Solution**:
```bash
# Check what's using the port
lsof -i :3000  # Or :8000, :9092

# Kill the process or change port in docker-compose.yml
```

#### 5. Container Out of Memory

**Symptom**: Services crash with "Killed" or OOM errors

**Solution**:
```bash
# Increase Docker Desktop memory allocation
# Docker Desktop > Settings > Resources > Memory > 4GB+

# Or reduce Kafka memory in docker-compose.yml
environment:
  KAFKA_HEAP_OPTS: "-Xmx256m -Xms256m"
```

---

## Development Tips

### 1. Fast Iteration Loop

```bash
# Rebuild only changed service
docker-compose up --build iss-producer

# View specific service logs
docker-compose logs -f iss-producer

# Exec into running container
docker-compose exec iss-producer /bin/sh
```

### 2. Inspect Kafka Topics

```bash
# List all topics
docker-compose exec kafka kafka-topics.sh \
  --bootstrap-server localhost:9092 --list

# Describe topic
docker-compose exec kafka kafka-topics.sh \
  --bootstrap-server localhost:9092 \
  --describe --topic iss-positions

# View messages
docker-compose exec kafka kafka-console-consumer.sh \
  --bootstrap-server localhost:9092 \
  --topic iss-positions \
  --from-beginning
```

### 3. Reset Kafka State

```bash
# Delete topic
docker-compose exec kafka kafka-topics.sh \
  --bootstrap-server localhost:9092 \
  --delete --topic iss-positions

# Recreate topic
docker-compose exec kafka kafka-topics.sh \
  --bootstrap-server localhost:9092 \
  --create --topic iss-positions \
  --partitions 3 --replication-factor 1
```

### 4. Mock ISS API (Testing)

For offline development or testing:

```bash
# Run mock API server
cd tests/mocks
python mock_iss_api.py  # Runs on port 8080

# Update producer to use mock
export ISS_API_URL=http://localhost:8080/v1/satellites/25544
```

---

## Environment Configuration

### Environment Variables

#### Producer Service

| Variable | Default | Description |
|----------|---------|-------------|
| `KAFKA_BOOTSTRAP_SERVERS` | `localhost:9092` | Kafka broker address |
| `KAFKA_TOPIC` | `iss-positions` | Topic to publish to |
| `ISS_API_URL` | `https://api.wheretheiss.at/v1/satellites/25544` | ISS API endpoint |
| `POLL_INTERVAL_SECONDS` | `10` | API polling interval |
| `LOG_LEVEL` | `INFO` | Logging verbosity |

#### Consumer/API Service

| Variable | Default | Description |
|----------|---------|-------------|
| `KAFKA_BOOTSTRAP_SERVERS` | `localhost:9092` | Kafka broker address |
| `KAFKA_TOPIC` | `iss-positions` | Topic to consume from |
| `KAFKA_GROUP_ID` | `iss-consumer-group` | Consumer group ID |
| `WEBSOCKET_PORT` | `8000` | WebSocket server port |
| `LOG_LEVEL` | `INFO` | Logging verbosity |

#### Frontend

| Variable | Default | Description |
|----------|---------|-------------|
| `VITE_WS_URL` | `ws://localhost:8000/ws/iss` | WebSocket endpoint URL |

### Override with `.env` File

Create `.env` in project root:

```env
# Kafka Configuration
KAFKA_BOOTSTRAP_SERVERS=localhost:9092

# ISS Producer
POLL_INTERVAL_SECONDS=15
LOG_LEVEL=DEBUG

# Consumer/API
WEBSOCKET_PORT=8000
```

Docker Compose will automatically load this file.

---

## Performance Tuning

### Local Development

For faster iteration during development:

```yaml
# docker-compose.override.yml
services:
  iss-producer:
    environment:
      POLL_INTERVAL_SECONDS: 30  # Slower polling to reduce API calls
  
  kafka:
    environment:
      KAFKA_HEAP_OPTS: "-Xmx256m -Xms256m"  # Reduce memory usage
```

### Production-Like Testing

To test production performance locally:

```bash
# Increase Kafka resources
# Simulate multiple consumers
docker-compose up --scale iss-consumer-api=3

# Load test WebSocket connections
npm install -g artillery
artillery quick --count 100 --num 10 ws://localhost:8000/ws/iss
```

---

## Next Steps

Once you have the application running locally:

1. **Explore the Code**: Review service implementations in `services/`
2. **Run Tests**: Execute test suites to verify functionality
3. **Make Changes**: Implement new features or fixes
4. **Test Locally**: Verify changes with Docker Compose
5. **Deploy to Kubernetes**: Follow deployment guide in `infrastructure/README.md`

---

## Additional Resources

- **Feature Specification**: `specs/001-iss-kafka-tracker/spec.md`
- **Implementation Plan**: `specs/001-iss-kafka-tracker/plan.md`
- **Data Model**: `specs/001-iss-kafka-tracker/data-model.md`
- **API Contracts**: `specs/001-iss-kafka-tracker/contracts/`
- **ISS API Documentation**: https://wheretheiss.at/w/developer
- **Strimzi Documentation**: https://strimzi.io/docs/
- **Docker Compose Reference**: https://docs.docker.com/compose/

---

## Support

For issues or questions:

1. Check troubleshooting section above
2. Review service logs: `docker-compose logs -f`
3. Check contract tests: `pytest tests/contract/ -v`
4. Consult feature specification and plan documents
