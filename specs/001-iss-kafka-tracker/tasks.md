# Tasks: ISS Real-Time Tracker

**Input**: Design documents from `/specs/001-iss-kafka-tracker/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/

**Tests**: Test tasks are NOT included in this implementation (no TDD requirement specified)

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

---

## ⚠️ Architecture Change: Python → Java Migration

**Date**: 2026-05-20  
**Reason**: The kafka-python library does not support Kafka 4.1.1 KRaft consumer groups.

**Migration Summary**:
- Original Python services implemented at `services/iss-producer/` and `services/iss-consumer-api/`
- New Java services implemented at `services/iss-producer-java/` and `services/iss-consumer-api-java/`
- Using Apache Kafka clients 4.1.1 (official Java library with full KRaft support)
- Python services remain in repository but are not used in docker-compose.yaml
- All task completion statuses below refer to the original Python implementation

**Current Stack**:
- Backend: Java 17 with Maven builds
- Kafka Client: kafka-clients 4.1.1 (Apache)
- WebSocket: Jetty 11.0.18
- Frontend: React + Vite (unchanged)

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

This project uses microservices architecture:
- **Producer service (Python - legacy)**: `services/iss-producer/`
- **Producer service (Java - active)**: `services/iss-producer-java/`
- **Consumer/API service (Python - legacy)**: `services/iss-consumer-api/`
- **Consumer/API service (Java - active)**: `services/iss-consumer-api-java/`
- **Frontend**: `frontend/`
- **Infrastructure**: `infrastructure/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic structure

- [x] T001 Create root project structure with services/, frontend/, infrastructure/ directories
- [x] T002 Create .gitignore file with Python, Node.js, Docker, and IDE patterns
- [x] T003 [P] Create .dockerignore files for each service directory
- [x] T004 [P] Create README.md with project overview and quickstart instructions
- [x] T005 Create docker-compose.yaml for local development environment in project root

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Producer Service Foundation

- [x] T006 Create services/iss-producer/requirements.txt with kafka-python, requests, pydantic
- [x] T007 [P] Create services/iss-producer/src/config.py for environment configuration
- [x] T008 [P] Create services/iss-producer/src/models.py with ISSPosition and PositionUpdate Pydantic models
- [x] T009 Create services/iss-producer/Dockerfile with multi-stage Alpine build

### Consumer/API Service Foundation

- [x] T010 Create services/iss-consumer-api/requirements.txt with kafka-python, fastapi, websockets, uvicorn
- [x] T011 [P] Create services/iss-consumer-api/src/config.py for environment configuration
- [x] T012 [P] Create services/iss-consumer-api/src/models.py with ISSPosition, PositionUpdate, ConnectionStatus Pydantic models
- [x] T013 Create services/iss-consumer-api/Dockerfile with multi-stage Alpine build

### Frontend Foundation

- [x] T014 Initialize Vite + React project in frontend/ with package.json
- [x] T015 [P] Create frontend/src/index.html as entry point
- [x] T016 [P] Create frontend/vite.config.js with dev server configuration
- [x] T017 [P] Create frontend/.eslintrc.cjs with React linting rules
- [x] T018 Create frontend/Dockerfile with Nginx for production serving

### Infrastructure Foundation

- [x] T019 [P] Create infrastructure/kafka/kafka-cluster.yaml for Strimzi Kafka cluster
- [x] T020 [P] Create infrastructure/kafka/kafka-topic.yaml for iss-positions topic configuration
- [x] T021 Create infrastructure/docker-compose.yaml with Zookeeper, Kafka, and all services

**Checkpoint**: Foundation ready - user story implementation can now begin in parallel

---

## Phase 3: User Stories 1 & 2 - Real-Time ISS Tracking (Priority: P1) 🎯 MVP

**Combined Goal**: Display ISS position on web page with automatic updates every 10 seconds

**Why Combined**: These stories are inseparable - viewing current location requires real-time updates to be meaningful

**Independent Test**: Open browser to http://localhost:3000, see ISS coordinates, wait 10+ seconds, verify coordinates update automatically without page refresh

### ISS Producer Service (Fetch & Publish)

- [x] T022 [P] [US1] Create services/iss-producer/src/iss_client.py with ISS API client and error handling
- [x] T023 [P] [US1] Create services/iss-producer/src/kafka_producer.py with Kafka producer setup and message publishing
- [x] T024 [US1] Create services/iss-producer/src/producer.py with main polling loop (10-second interval)
- [x] T025 [US1] Add exponential backoff retry logic for API failures in services/iss-producer/src/iss_client.py
- [x] T026 [US1] Add Kafka connection retry logic in services/iss-producer/src/kafka_producer.py

### ISS Consumer/API Service (Consume & Broadcast)

- [x] T027 [P] [US1] Create services/iss-consumer-api/src/kafka_consumer.py with Kafka consumer setup
- [x] T028 [P] [US1] Create services/iss-consumer-api/src/websocket_server.py with FastAPI WebSocket endpoint
- [x] T029 [US1] Create services/iss-consumer-api/src/consumer.py with consumer loop and WebSocket broadcast logic
- [x] T030 [US1] Implement connection_ack message in services/iss-consumer-api/src/websocket_server.py
- [x] T031 [US1] Implement position_update broadcast in services/iss-consumer-api/src/websocket_server.py
- [x] T032 [US1] Add client connection management (add/remove) in services/iss-consumer-api/src/websocket_server.py
- [x] T033 [US2] Implement ping/pong heartbeat mechanism in services/iss-consumer-api/src/websocket_server.py

### Frontend Application (Display & Auto-Update)

- [x] T034 [P] [US1] Create frontend/src/services/websocket.js with WebSocket client and message handling
- [x] T035 [P] [US1] Create frontend/src/components/CoordinateDisplay.jsx to format and display lat/long
- [x] T036 [P] [US1] Create frontend/src/components/StatusIndicator.jsx for connection status
- [x] T037 [US1] Create frontend/src/components/ISSTracker.jsx as main container with WebSocket hook
- [x] T038 [US1] Create frontend/src/App.jsx with ISSTracker component and layout
- [x] T039 [US1] Create frontend/src/main.jsx as React entry point
- [x] T040 [US1] Add CSS styling in frontend/src/App.css for dashboard layout
- [x] T041 [US2] Implement WebSocket reconnection logic with exponential backoff in frontend/src/services/websocket.js
- [x] T042 [US2] Add last update timestamp display in frontend/src/components/StatusIndicator.jsx

### Integration & Deployment

- [x] T043 [US1] Update docker-compose.yaml with environment variables for all services
- [x] T044 [US1] Configure Kafka topic iss-positions with 3 partitions and 1-hour retention
- [x] T045 [US1] Test end-to-end flow: API → Producer → Kafka → Consumer → WebSocket → Frontend

**Checkpoint**: At this point, MVP should be fully functional - ISS position displays and updates every 10 seconds

---

## Phase 4: User Story 3 - Continuous Availability (Priority: P2)

**Goal**: Ensure service reliability with health checks, monitoring, and Kubernetes deployment support

**Independent Test**: Deploy to Kubernetes, simulate pod failure, verify service recovers automatically

### Health & Monitoring Endpoints

- [x] T046 [P] [US3] Create services/iss-producer/src/api.py with FastAPI health endpoints
- [x] T047 [P] [US3] Add GET /health endpoint with Kafka connectivity check in services/iss-producer/src/api.py
- [x] T048 [P] [US3] Add GET /ready endpoint with ISS API reachability check in services/iss-producer/src/api.py
- [x] T049 [P] [US3] Add GET /health endpoint in services/iss-consumer-api/src/websocket_server.py
- [x] T050 [P] [US3] Add GET /ready endpoint with Kafka consumer status in services/iss-consumer-api/src/websocket_server.py
- [x] T051 [P] [US3] Add GET /metrics endpoint with Prometheus format in services/iss-consumer-api/src/websocket_server.py
- [x] T052 [P] [US3] Add GET /info endpoint with service metadata in services/iss-consumer-api/src/websocket_server.py

### Error Handling & Resilience

- [x] T053 [US3] Add graceful shutdown handler in services/iss-producer/src/producer.py
- [x] T054 [US3] Add graceful shutdown handler in services/iss-consumer-api/src/consumer.py
- [x] T055 [US3] Implement structured logging with context in services/iss-producer/src/producer.py
- [x] T056 [US3] Implement structured logging with context in services/iss-consumer-api/src/consumer.py
- [x] T057 [US3] Add error boundary in frontend/src/App.jsx for runtime errors

### Kubernetes Deployment

- [x] T058 [P] [US3] Create infrastructure/kubernetes/configmap.yaml with environment configuration
- [x] T059 [P] [US3] Create infrastructure/kubernetes/iss-producer-deployment.yaml with replica=1, resource limits, liveness probe
- [x] T060 [P] [US3] Create infrastructure/kubernetes/iss-consumer-api-deployment.yaml with replica=2-5, HPA, readiness probe
- [x] T061 [P] [US3] Create infrastructure/kubernetes/frontend-deployment.yaml with replica=2, Nginx config
- [x] T062 [P] [US3] Create infrastructure/kubernetes/ingress.yaml with TLS and routing rules
- [x] T063 [US3] Create infrastructure/kubernetes/hpa.yaml for consumer-api autoscaling

**Checkpoint**: All user stories should now be independently functional with production-ready reliability

---

## Phase 5: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that affect multiple user stories

- [x] T064 [P] Add comprehensive comments and docstrings to all Python modules
- [x] T065 [P] Add JSDoc comments to all React components and services
- [x] T066 [P] Create services/iss-producer/tests/test_iss_client.py for unit testing API client
- [x] T067 [P] Create services/iss-consumer-api/tests/test_websocket.py for WebSocket contract testing
- [x] T068 Update README.md with architecture diagrams and deployment instructions
- [x] T069 Create infrastructure/README.md with Kubernetes deployment guide
- [x] T070 Verify all contracts match implementation (Kafka messages, WebSocket protocol, REST API)
- [x] T071 Run quickstart.md validation to ensure local development works
- [x] T072 Performance testing: Verify <2 second latency end-to-end
- [x] T073 Load testing: Verify 100+ concurrent WebSocket connections
- [x] T074 Security review: Check for exposed secrets, validate input sanitization

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Stories 1 & 2 (Phase 3)**: Depends on Foundational phase completion (MVP)
- **User Story 3 (Phase 4)**: Depends on Phase 3 completion (reliability layer)
- **Polish (Phase 5)**: Depends on all user stories being complete

### User Story Dependencies

- **User Stories 1 & 2 (P1)**: Combined into single phase - inseparable functionality
- **User Story 3 (P2)**: Builds on top of Stories 1 & 2 - adds reliability features

### Within Each User Story

- Producer service tasks before integration tests
- Consumer service tasks before integration tests
- Frontend tasks before end-to-end testing
- Health endpoints after core service logic
- Kubernetes manifests after health endpoints

### Parallel Opportunities

**Within Phase 2 (Foundational)**:
- T007, T008 (Producer config & models) || T011, T012 (Consumer config & models)
- T015, T016, T017 (Frontend config files) in parallel
- T019, T020 (Kafka manifests) in parallel

**Within Phase 3 (User Stories 1 & 2)**:
- T022, T023 (Producer modules) in parallel
- T027, T028 (Consumer modules) in parallel  
- T034, T035, T036 (Frontend components) in parallel

**Within Phase 4 (User Story 3)**:
- T046, T047, T048 (Producer health endpoints) in parallel
- T049, T050, T051, T052 (Consumer health endpoints) in parallel
- T058, T059, T060, T061, T062 (Kubernetes manifests) in parallel

**Within Phase 5 (Polish)**:
- T064, T065 (Documentation) in parallel
- T066, T067 (Tests) in parallel

---

## Parallel Example: Foundational Phase

```bash
# Launch Producer foundation tasks together:
Task: "Create services/iss-producer/src/config.py for environment configuration"
Task: "Create services/iss-producer/src/models.py with ISSPosition and PositionUpdate Pydantic models"

# Launch Consumer foundation tasks together:
Task: "Create services/iss-consumer-api/src/config.py for environment configuration"
Task: "Create services/iss-consumer-api/src/models.py with ISSPosition, PositionUpdate, ConnectionStatus Pydantic models"

# Launch Frontend foundation tasks together:
Task: "Create frontend/src/index.html as entry point"
Task: "Create frontend/vite.config.js with dev server configuration"
Task: "Create frontend/.eslintrc.cjs with React linting rules"
```

---

## Parallel Example: User Stories 1 & 2

```bash
# Launch Producer service modules together:
Task: "Create services/iss-producer/src/iss_client.py with ISS API client and error handling"
Task: "Create services/iss-producer/src/kafka_producer.py with Kafka producer setup and message publishing"

# Launch Consumer service modules together:
Task: "Create services/iss-consumer-api/src/kafka_consumer.py with Kafka consumer setup"
Task: "Create services/iss-consumer-api/src/websocket_server.py with FastAPI WebSocket endpoint"

# Launch Frontend components together:
Task: "Create frontend/src/services/websocket.js with WebSocket client and message handling"
Task: "Create frontend/src/components/CoordinateDisplay.jsx to format and display lat/long"
Task: "Create frontend/src/components/StatusIndicator.jsx for connection status"
```

---

## Implementation Strategy

### MVP First (User Stories 1 & 2 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)
3. Complete Phase 3: User Stories 1 & 2 (Combined MVP)
4. **STOP and VALIDATE**: Test MVP independently using docker-compose
5. Deploy/demo if ready

### Incremental Delivery

1. Complete Setup + Foundational → Foundation ready
2. Add User Stories 1 & 2 → Test independently → Deploy/Demo (MVP!)
3. Add User Story 3 → Test independently → Deploy to Kubernetes
4. Add Polish → Final production deployment
5. Each phase adds value without breaking previous functionality

### Parallel Team Strategy

With multiple developers:

1. Team completes Setup + Foundational together
2. Once Foundational is done:
   - Developer A: Producer service (T022-T026)
   - Developer B: Consumer/API service (T027-T033)
   - Developer C: Frontend application (T034-T042)
3. Integrate together at checkpoint (T043-T045)
4. Proceed to User Story 3 in parallel again

---

## Task Summary

**Total Tasks**: 74

**By Phase**:
- Phase 1 (Setup): 5 tasks
- Phase 2 (Foundational): 16 tasks
- Phase 3 (User Stories 1 & 2 - MVP): 24 tasks
- Phase 4 (User Story 3): 18 tasks
- Phase 5 (Polish): 11 tasks

**By User Story**:
- US1 & US2 (Combined MVP): 24 tasks
- US3 (Reliability): 18 tasks
- Setup/Foundation/Polish: 32 tasks

**Parallel Opportunities**: 45 tasks marked [P] can run in parallel with other tasks in same phase

**Independent Test Criteria**:
- **MVP (US1 & US2)**: Open http://localhost:3000, see coordinates, wait 10s, verify auto-update
- **US3 (Reliability)**: Deploy to K8s, kill pod, verify recovery within 30s

**Suggested MVP Scope**: Complete through Phase 3 (Setup + Foundational + User Stories 1 & 2)

---

## Notes

- [P] tasks = different files, no dependencies - can run in parallel
- [Story] label maps task to specific user story for traceability
- Each user story should be independently completable and testable
- Commit after each task or logical group of related tasks
- Stop at checkpoints to validate functionality before proceeding
- User Stories 1 & 2 combined because they're inseparable (can't view current location without updates)
- Tests are minimal (only critical contract tests) since TDD was not requested in specification
- Docker Compose for local development, Kubernetes for production deployment
- ~~All services use Alpine Linux base images for minimal container size~~ (Updated: Java services use Eclipse Temurin base images)
- **Architecture updated 2026-05-20**: Services migrated from Python to Java for Kafka 4.1.1 KRaft compatibility
