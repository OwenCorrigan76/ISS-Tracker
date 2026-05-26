# Tasks: Local Kubernetes Development Environment Migration

**Input**: Design documents from `/specs/002-minikube-strimzi-migration/`
**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: This is an infrastructure migration focused on deployment validation, not application code changes. Test tasks are manual verification steps documented in quickstart.md.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each deployment capability.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- **Infrastructure**: `infrastructure/k8s/` (Kubernetes manifests), `infrastructure/scripts/` (setup scripts)
- **Services**: `services/iss-producer-java/`, `services/iss-consumer-api-java/`, `frontend/` (existing, unchanged)
- **Documentation**: `specs/002-minikube-strimzi-migration/` (feature docs)

---

## Phase 1: Setup (Infrastructure Foundation)

**Purpose**: Create infrastructure directory structure and base configuration files

- [x] T001 Create infrastructure directory structure: `infrastructure/k8s/`, `infrastructure/scripts/`
- [x] T002 Create namespace manifest at `infrastructure/k8s/namespace.yaml` for kafka namespace
- [x] T003 [P] Create .gitignore entries for Minikube/kubectl temporary files
- [x] T004 [P] Document infrastructure structure in `infrastructure/README.md`

---

## Phase 2: Foundational (Minikube & Strimzi Setup)

**Purpose**: Core Kubernetes cluster and Kafka operator that MUST be ready before ANY user story can be implemented

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [x] T005 Create Minikube setup script at `infrastructure/scripts/minikube-setup.sh` (start cluster with 4 CPU, 8GB RAM, Docker driver, enable ingress)
- [x] T006 Create Strimzi installation script at `infrastructure/scripts/strimzi-install.sh` (create kafka namespace, apply Strimzi CRDs and operator)
- [x] T007 Create Kafka cluster manifest at `infrastructure/k8s/kafka-cluster.yaml` (Strimzi Kafka CRD with version 4.1.1, KRaft mode, 1 broker, ephemeral storage per research.md)
- [x] T008 Create KafkaTopic manifest at `infrastructure/k8s/kafka-topic.yaml` (iss-positions topic with 3 partitions, 1 replica, 7-day retention per kafka-topic-contract.md)
- [ ] T009 Test Minikube and Strimzi installation: verify cluster starts, operator deploys, Kafka cluster reaches Ready state

**Checkpoint**: Foundation ready - Minikube cluster running, Strimzi operator deployed, Kafka cluster operational

---

## Phase 3: User Story 1 - Local Development Environment Startup (Priority: P1) 🎯 MVP

**Goal**: Developers can start the complete local environment (Kafka + all services) with a single command and verify all services are accessible

**Independent Test**: Run full deployment script, verify all pods Running, access frontend in browser, confirm ISS position updates every 10 seconds

### Implementation for User Story 1

- [x] T010 [P] [US1] Create producer ConfigMap at `infrastructure/k8s/producer-configmap.yaml` with Kafka bootstrap servers, topic, ISS API URL, poll interval per configuration-contract.md
- [x] T011 [P] [US1] Create consumer ConfigMap at `infrastructure/k8s/consumer-configmap.yaml` with Kafka bootstrap servers, topic, group ID, WebSocket port per configuration-contract.md
- [x] T012 [P] [US1] Create frontend ConfigMap at `infrastructure/k8s/frontend-configmap.yaml` with WebSocket URL per configuration-contract.md
- [x] T013 [P] [US1] Create producer Deployment manifest at `infrastructure/k8s/producer-deployment.yaml` with init container for Kafka readiness, resource limits per data-model.md
- [x] T014 [P] [US1] Create consumer Deployment manifest at `infrastructure/k8s/consumer-deployment.yaml` with init container, readiness probe at /ready, resource limits per data-model.md
- [x] T015 [P] [US1] Create frontend Deployment manifest at `infrastructure/k8s/frontend-deployment.yaml` with resource limits per data-model.md
- [x] T016 [P] [US1] Create consumer Service manifest at `infrastructure/k8s/consumer-service.yaml` (ClusterIP type, port 8000 per kubernetes-services.md)
- [x] T017 [P] [US1] Create frontend Service manifest at `infrastructure/k8s/frontend-service.yaml` (LoadBalancer type, port 80 per kubernetes-services.md)
- [x] T018 [US1] Create deployment script at `infrastructure/scripts/deploy-all.sh` (apply Kafka cluster, wait for Ready, apply topic, deploy services in order, wait for pods Ready, output access instructions)
- [x] T019 [US1] Update quickstart.md with full deployment workflow: Minikube setup, Strimzi install, deploy-all.sh, access methods
- [ ] T020 [US1] Manual test: Complete fresh deployment following quickstart.md, verify frontend shows ISS updates, check all pods 1/1 Ready

**Checkpoint**: At this point, User Story 1 should be fully functional - complete stack deployable with single script, all services accessible

---

## Phase 4: User Story 2 - Service Configuration Management (Priority: P2)

**Goal**: Developers can modify service configurations (API endpoints, polling intervals, logging levels) without rebuilding container images

**Independent Test**: Change POLL_INTERVAL_SECONDS in producer ConfigMap from 10 to 15, apply ConfigMap, restart producer deployment, verify producer logs show 15-second intervals

### Implementation for User Story 2

- [x] T021 [US2] Document ConfigMap update workflow in quickstart.md (edit YAML, kubectl apply, kubectl rollout restart, verify)
- [x] T022 [P] [US2] Add configuration validation to deploy-all.sh (check required env vars present in ConfigMaps before deployment)
- [x] T023 [US2] Create example configuration override files at `infrastructure/k8s/examples/` (producer-config-debug.yaml with LOG_LEVEL=DEBUG, producer-config-fast-poll.yaml with POLL_INTERVAL_SECONDS=5)
- [ ] T024 [US2] Manual test: Update each service ConfigMap (producer, consumer, frontend), apply changes, verify services pick up new configuration without pod recreation
- [x] T025 [US2] Document ConfigMap size limits and best practices in configuration-contract.md (currently using <1% of 1MiB limit)

**Checkpoint**: At this point, User Stories 1 AND 2 should both work - full deployment works, and configuration can be updated independently

---

## Phase 5: User Story 3 - Message Broker Health Verification (Priority: P2)

**Goal**: Developers can verify Kafka broker health, message flow, and consumer group lag to troubleshoot data pipeline issues

**Independent Test**: Query Kafka cluster status, describe iss-positions topic, check consumer group lag - all should return healthy status with lag <100 messages

### Implementation for User Story 3

- [x] T026 [P] [US3] Create Kafka diagnostic script at `infrastructure/scripts/kafka-diagnostics.sh` (check cluster status, list topics, describe iss-positions, show consumer group lag)
- [x] T027 [P] [US3] Create consumer lag monitoring script at `infrastructure/scripts/check-consumer-lag.sh` (query iss-consumer-group lag, alert if >1000 messages)
- [x] T028 [US3] Add health verification section to quickstart.md (how to check Kafka cluster Ready status, verify topic exists, monitor consumer lag)
- [x] T029 [US3] Document Kafka diagnostic commands in quickstart.md (kafka-topics.sh, kafka-consumer-groups.sh, kafka-console-consumer.sh usage)
- [x] T030 [US3] Create troubleshooting flowchart in `infrastructure/TROUBLESHOOTING.md` (symptom → diagnosis → solution for common Kafka issues)
- [ ] T031 [US3] Manual test: Run all diagnostic scripts, verify correct output for healthy cluster, intentionally stop producer and verify lag detection

**Checkpoint**: All three user stories should now work independently - deployment, configuration updates, and health verification all functional

---

## Phase 6: User Story 4 - Service Isolation and Independent Restart (Priority: P3)

**Goal**: Developers can restart individual services to test changes or recover from errors without affecting the entire stack

**Independent Test**: Delete producer pod, verify consumer/API/frontend continue running, verify new producer pod auto-starts and reconnects

### Implementation for User Story 4

- [x] T032 [US4] Document individual service restart procedures in quickstart.md (kubectl rollout restart deployment/<service>, kubectl delete pod <pod-name>)
- [x] T033 [P] [US4] Add service-specific restart scripts: `infrastructure/scripts/restart-producer.sh`, `infrastructure/scripts/restart-consumer.sh`, `infrastructure/scripts/restart-frontend.sh`
- [x] T034 [US4] Create service dependency validation in deploy-all.sh (check init containers succeed, readiness probes pass before marking deployment complete)
- [x] T035 [US4] Document pod auto-restart behavior in data-model.md (Deployment controller reconciliation, restartPolicy: Always, backoff behavior)
- [ ] T036 [US4] Manual test: Stop each service individually (delete pod), verify other services unaffected, verify auto-restart within 30 seconds
- [ ] T037 [US4] Manual test: Simulate crash scenarios (kill Kafka pod, producer pod, consumer pod), verify graceful recovery and reconnection

**Checkpoint**: All user stories should now be independently functional - full lifecycle management of Kubernetes deployment

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that affect multiple user stories and final cleanup

- [x] T038 [P] Create cleanup script at `infrastructure/scripts/cleanup.sh` (delete all application resources, optionally delete Kafka cluster, optionally delete Strimzi operator, optionally delete Minikube cluster)
- [x] T039 [P] Add parallel execution examples to tasks.md (show which manifests can be applied concurrently)
- [x] T040 [P] Document Docker Compose to Kubernetes migration path in quickstart.md (comparison table, transition strategy, rollback procedure)
- [x] T041 [P] Add resource monitoring section to quickstart.md (kubectl top pods, kubectl top nodes, Minikube dashboard access)
- [x] T042 [P] Create validation checklist at `infrastructure/VALIDATION.md` (pre-deployment checks, post-deployment verification, health checks)
- [x] T043 Add advanced topics to quickstart.md (Minikube addons, Kafka topic management, consumer group monitoring, persistent logging)
- [x] T044 Document image build workflow in quickstart.md (eval $(minikube docker-env), docker build, imagePullPolicy: Never)
- [x] T045 Create platform-specific notes in quickstart.md (macOS, Linux, Windows considerations for Minikube)
- [ ] T046 Run complete quickstart.md validation: fresh Minikube cluster → full deployment → all user stories verified → cleanup
- [x] T047 Update main project README.md to reference new Kubernetes deployment option alongside Docker Compose

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Stories (Phase 3-6)**: All depend on Foundational phase completion
  - User stories can then proceed in parallel (if staffed)
  - Or sequentially in priority order (P1 → P2 → P3)
- **Polish (Phase 7)**: Depends on all desired user stories being complete

### User Story Dependencies

- **User Story 1 (P1)**: Can start after Foundational (Phase 2) - No dependencies on other stories
- **User Story 2 (P2)**: Can start after Foundational (Phase 2) - Independent of US1 but builds on deployment infrastructure
- **User Story 3 (P2)**: Can start after Foundational (Phase 2) - Independent of US1/US2, requires Kafka cluster operational
- **User Story 4 (P3)**: Can start after Foundational (Phase 2) - Independent testing of restart behavior, validates US1 deployment resilience

### Within Each User Story

- ConfigMaps before Deployments (Deployments reference ConfigMaps)
- Deployments before Services (Services select pods created by Deployments)
- Manifests before deployment script (script applies manifests)
- Deployment script before manual testing (need running environment to test)

### Parallel Opportunities

- All Setup tasks marked [P] can run in parallel (different files)
- Within Foundational phase: Scripts T005, T006 are sequential (Minikube must be ready before Strimzi), but manifests T007, T008 can be prepared in parallel
- Once Foundational phase completes, all user stories can start in parallel (if team capacity allows):
  - US1: Infrastructure deployment
  - US2: Configuration management
  - US3: Health verification
  - US4: Restart resilience
- ConfigMaps within US1 (T010, T011, T012) can be created in parallel
- Deployment manifests within US1 (T013, T014, T015) can be created in parallel
- Service manifests within US1 (T016, T017) can be created in parallel
- Scripts within US3 (T026, T027) can be created in parallel
- Scripts within US4 (T033) can be created in parallel
- All Polish tasks marked [P] can run in parallel

---

## Parallel Example: User Story 1 (Infrastructure Deployment)

```bash
# Launch all ConfigMap creation tasks together:
Task: "Create producer ConfigMap at infrastructure/k8s/producer-configmap.yaml"
Task: "Create consumer ConfigMap at infrastructure/k8s/consumer-configmap.yaml"
Task: "Create frontend ConfigMap at infrastructure/k8s/frontend-configmap.yaml"

# Launch all Deployment manifest creation tasks together (after ConfigMaps):
Task: "Create producer Deployment at infrastructure/k8s/producer-deployment.yaml"
Task: "Create consumer Deployment at infrastructure/k8s/consumer-deployment.yaml"
Task: "Create frontend Deployment at infrastructure/k8s/frontend-deployment.yaml"

# Launch all Service manifest creation tasks together (after Deployments):
Task: "Create consumer Service at infrastructure/k8s/consumer-service.yaml"
Task: "Create frontend Service at infrastructure/k8s/frontend-service.yaml"
```

---

## Parallel Example: User Story 3 (Health Verification)

```bash
# Launch all diagnostic script creation tasks together:
Task: "Create Kafka diagnostic script at infrastructure/scripts/kafka-diagnostics.sh"
Task: "Create consumer lag monitoring script at infrastructure/scripts/check-consumer-lag.sh"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (4 tasks, ~15 minutes)
2. Complete Phase 2: Foundational (5 tasks, ~30 minutes including cluster startup)
3. Complete Phase 3: User Story 1 (11 tasks, ~1-2 hours for manifest creation and testing)
4. **STOP and VALIDATE**: Test User Story 1 independently
   - Fresh Minikube cluster
   - Run deploy-all.sh
   - Access frontend in browser
   - Verify ISS position updates every 10 seconds
5. Deploy/demo if ready

**MVP Delivers**: Complete Kubernetes-based ISS tracker deployment with single-command startup

### Incremental Delivery

1. Complete Setup + Foundational → Foundation ready (Minikube + Strimzi operational)
2. Add User Story 1 → Test independently → Deploy/Demo (MVP! Full stack on Kubernetes)
3. Add User Story 2 → Test independently → Deploy/Demo (Configuration management capability)
4. Add User Story 3 → Test independently → Deploy/Demo (Health monitoring and diagnostics)
5. Add User Story 4 → Test independently → Deploy/Demo (Service resilience validation)
6. Add Polish → Complete migration with full documentation
7. Each story adds value without breaking previous stories

### Parallel Team Strategy

With multiple developers:

1. Team completes Setup + Foundational together (critical path, ~45 minutes)
2. Once Foundational is done:
   - **Developer A**: User Story 1 (Core deployment infrastructure)
   - **Developer B**: User Story 2 (Configuration management, depends on US1 manifests as reference)
   - **Developer C**: User Story 3 (Health verification tools)
   - **Developer D**: User Story 4 (Restart resilience testing)
3. Stories complete and integrate independently
4. Final integration test: All capabilities working together

**Note**: US1 should complete first as it establishes the deployment patterns that US2-US4 build upon. However, US2-US4 can be worked on in parallel once US1 manifests are available for reference.

---

## Notes

- **[P] tasks** = different files, no dependencies, can run in parallel
- **[Story] label** maps task to specific user story for traceability
- Each user story should be independently completable and testable
- This is an infrastructure migration, not application code changes - existing services remain unchanged
- Container images built from existing service directories (services/iss-producer-java/, services/iss-consumer-api-java/, frontend/)
- All manifests should be committed to version control for reproducible deployments
- Scripts should be idempotent (safe to re-run) and include error handling
- Manual tests document expected behavior for future automation
- Docker Compose deployment remains available during transition for rollback safety
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
- Avoid: hardcoded values (use ConfigMaps), missing file paths, tasks without verification steps

---

## Task Summary

- **Total Tasks**: 47
- **Phase 1 (Setup)**: 4 tasks
- **Phase 2 (Foundational)**: 5 tasks (CRITICAL PATH - blocks all stories)
- **Phase 3 (US1 - Deployment)**: 11 tasks 🎯 MVP
- **Phase 4 (US2 - Configuration)**: 5 tasks
- **Phase 5 (US3 - Health)**: 6 tasks
- **Phase 6 (US4 - Resilience)**: 6 tasks
- **Phase 7 (Polish)**: 10 tasks

**Parallel Opportunities**: 24 tasks marked [P] can run in parallel within their phase or story

**MVP Scope**: Phases 1-3 (20 tasks) deliver complete Kubernetes deployment capability

**Estimated Timeline**:
- MVP (Phases 1-3): 2-4 hours
- Full Feature (All phases): 6-10 hours
- With parallel execution (4 developers): 4-6 hours
