# Implementation Plan: Local Kubernetes Development Environment Migration

**Branch**: `002-minikube-strimzi-migration` | **Date**: 2026-05-26 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `/specs/002-minikube-strimzi-migration/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command. See `.specify/templates/plan-template.md` for the execution workflow.

## Summary

Migrate the ISS Kafka Tracker from Docker Compose to a Minikube-based local Kubernetes environment, using Strimzi Operator to manage Kafka 4.1.1 cluster in KRaft mode. The migration maintains complete feature parity while providing a production-like development environment with container orchestration, declarative infrastructure, and improved service isolation.

## Technical Context

**Language/Version**: Java 17 (existing microservices), YAML (Kubernetes manifests)
**Primary Dependencies**: Minikube (local K8s), Strimzi Operator 0.50.0+, Kafka 4.1.1, existing Java services (iss-producer-java, iss-consumer-api-java), React 18 frontend  
**Storage**: Kafka message broker with ephemeral storage (local development), no persistent database  
**Testing**: Existing Java tests (JUnit), integration tests for K8s deployment, manifest validation  
**Target Platform**: Minikube on macOS/Linux/Windows (Kubernetes 1.28+), local development environment
**Project Type**: Event-driven microservices architecture with message broker orchestration  
**Performance Goals**: Maintain 10-second ISS position update frequency, <5 minute environment startup, <30 second service restart  
**Constraints**: Local development hardware limits (8GB RAM, 4 CPU cores), no external dependencies beyond ISS API, offline-capable once running  
**Scale/Scope**: Single-developer local environment, 4 services (Kafka, producer, consumer/API, frontend), 1 message topic with 3 partitions

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

**Status**: No project constitution defined yet (`.specify/memory/constitution.md` is still a template)

**Notes**: 
- This migration maintains existing architecture patterns established in feature 001
- No new architectural principles being introduced
- Once a constitution is established, this migration should be reviewed for compliance

## Project Structure

### Documentation (this feature)

```text
specs/[###-feature]/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
services/
├── iss-producer-java/        # ISS position producer service (existing)
│   ├── src/
│   ├── Dockerfile
│   └── pom.xml
└── iss-consumer-api-java/    # ISS consumer/WebSocket API service (existing)
    ├── src/
    ├── Dockerfile
    └── pom.xml

frontend/                      # React frontend (existing)
├── src/
│   ├── components/
│   └── services/
├── Dockerfile
└── package.json

infrastructure/
├── docker-compose.yaml        # Existing Docker Compose (will be deprecated)
├── k8s/                       # NEW: Kubernetes manifests
│   ├── namespace.yaml
│   ├── kafka-cluster.yaml     # Strimzi Kafka CRD
│   ├── kafka-topic.yaml       # KafkaTopic CRD
│   ├── producer-deployment.yaml
│   ├── producer-configmap.yaml
│   ├── consumer-deployment.yaml
│   ├── consumer-configmap.yaml
│   ├── consumer-service.yaml
│   ├── frontend-deployment.yaml
│   ├── frontend-configmap.yaml
│   └── frontend-service.yaml
└── scripts/
    ├── minikube-setup.sh      # NEW: Minikube initialization
    ├── strimzi-install.sh     # NEW: Strimzi operator installation
    ├── deploy-all.sh          # NEW: Full stack deployment
    └── cleanup.sh             # NEW: Environment teardown

specs/002-minikube-strimzi-migration/  # This feature documentation
├── spec.md
├── plan.md                    # This file
├── research.md                # To be created
├── data-model.md              # To be created
├── quickstart.md              # To be created
└── contracts/                 # To be created
```

**Structure Decision**: Microservices architecture with separate frontend and backend services. This migration adds Kubernetes infrastructure manifests and scripts while preserving existing service code unchanged. The Docker Compose setup remains for backward compatibility during transition.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No constitution violations to track. This migration maintains existing architectural patterns and does not introduce new complexity beyond the Kubernetes orchestration layer itself, which is a deployment concern rather than an architectural principle violation.
