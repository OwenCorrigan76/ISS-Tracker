# Implementation Plan: ISS Real-Time Tracker

**Branch**: `001-iss-kafka-tracker` | **Date**: 2026-05-19 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `/specs/001-iss-kafka-tracker/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command. See `.specify/templates/plan-template.md` for the execution workflow.

## Summary

Build a real-time ISS position tracking web application that fetches satellite coordinates from a public API every 10 seconds, distributes updates through Kafka messaging, and displays live position data on a browser-based dashboard. The system uses Python microservices, Strimzi Kafka for pub/sub messaging, containerized components for Kubernetes deployment, and a React-based frontend for real-time visualization.

## Technical Context

**Language/Version**: Python 3.11+ (backend services), JavaScript ES6+ (frontend)
**Primary Dependencies**: 
- Backend: `kafka-python` (Kafka client), `requests` (HTTP client), `Flask`/`FastAPI` (web server for API/WebSocket)
- Frontend: React 18+ OR Vanilla JavaScript with modern browser APIs
- Infrastructure: Strimzi Kafka Operator, Docker, Kubernetes
**Storage**: Kafka topics (transient streaming data), no persistent database required
**Testing**: pytest (Python backend), Jest/React Testing Library (frontend)
**Target Platform**: Kubernetes cluster (any cloud provider or on-premises)
**Project Type**: Distributed web application (microservices architecture)
**Performance Goals**: 
- Update latency: <2 seconds from API fetch to UI display
- Support 100+ concurrent WebSocket connections
- Kafka throughput: 10 messages/second (1 position update every 10 seconds)
**Constraints**: 
- API rate limits: https://api.wheretheiss.at/v1/satellites/25544 (free tier, check rate limits)
- Kafka message retention: 1 hour (position data is transient)
- Container size: <500MB per service
- Browser compatibility: Modern browsers with WebSocket support (Chrome, Firefox, Safari, Edge)
**Scale/Scope**: 
- 100 concurrent users (initial deployment)
- 3 microservices (producer, consumer/API, frontend)
- Single Kafka topic with 3 partitions

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

**Status**: No project constitution defined yet. This is the first feature.

**Notes**:
- Constitution file contains only template placeholders
- Recommended to establish constitution principles after this MVP implementation
- Current architecture follows standard microservices patterns with proper separation of concerns

## Project Structure

### Documentation (this feature)

```text
specs/001-iss-kafka-tracker/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
# Microservices architecture with frontend/backend separation

# Backend services
services/
├── iss-producer/              # Kafka producer service
│   ├── src/
│   │   ├── producer.py        # Main producer logic
│   │   ├── iss_client.py      # ISS API client
│   │   └── config.py          # Configuration
│   ├── tests/
│   │   ├── test_producer.py
│   │   └── test_iss_client.py
│   ├── Dockerfile
│   └── requirements.txt
│
├── iss-consumer-api/          # Kafka consumer + WebSocket server
│   ├── src/
│   │   ├── consumer.py        # Kafka consumer logic
│   │   ├── websocket_server.py # WebSocket endpoint
│   │   ├── api.py             # REST API (optional healthcheck)
│   │   └── config.py          # Configuration
│   ├── tests/
│   │   ├── test_consumer.py
│   │   └── test_websocket.py
│   ├── Dockerfile
│   └── requirements.txt

# Frontend application
frontend/
├── src/
│   ├── components/
│   │   ├── ISSTracker.jsx     # Main tracker component
│   │   ├── CoordinateDisplay.jsx
│   │   └── StatusIndicator.jsx
│   ├── services/
│   │   └── websocket.js       # WebSocket client
│   ├── App.jsx
│   ├── index.html
│   └── main.jsx
├── public/
│   └── assets/
├── tests/
│   └── components/
├── Dockerfile
├── package.json
└── vite.config.js             # Build tool config

# Infrastructure as Code
infrastructure/
├── kafka/
│   ├── kafka-cluster.yaml     # Strimzi Kafka cluster definition
│   ├── kafka-topic.yaml       # Topic configuration
│   └── kafka-user.yaml        # SASL/TLS config (if needed)
├── kubernetes/
│   ├── iss-producer-deployment.yaml
│   ├── iss-consumer-api-deployment.yaml
│   ├── frontend-deployment.yaml
│   ├── ingress.yaml           # External access configuration
│   └── configmap.yaml         # Environment configuration
└── docker-compose.yaml        # Local development setup

# Repository root files
├── README.md
├── CLAUDE.md
└── .gitignore
```

**Structure Decision**: 

Microservices architecture chosen for the following reasons:

1. **Independent Scaling**: Producer (CPU-bound API polling) and consumer/API (I/O-bound WebSocket connections) have different resource profiles
2. **Kafka Integration**: Natural fit for event-driven architecture with producer/consumer separation
3. **Deployment Flexibility**: Each service can be deployed, updated, and scaled independently in Kubernetes
4. **Technology Separation**: Python backend services, JavaScript/React frontend with clear boundaries

The structure separates concerns into:
- `services/iss-producer`: Polls ISS API every 10 seconds, publishes to Kafka topic
- `services/iss-consumer-api`: Consumes from Kafka, broadcasts to WebSocket clients
- `frontend`: React SPA that connects via WebSocket for real-time updates
- `infrastructure`: Declarative Kubernetes and Kafka configurations

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

N/A - No constitution defined yet for this greenfield project.
