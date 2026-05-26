# Data Model: Local Kubernetes Development Environment

**Feature**: 002-minikube-strimzi-migration  
**Date**: 2026-05-26  
**Purpose**: Define Kubernetes resources and configuration structure

## Overview

This feature introduces Kubernetes-native resource definitions for managing the ISS Kafka Tracker in a local Minikube environment. The data model encompasses infrastructure resources (Kafka cluster, topics) and application resources (deployments, services, configuration).

## Kubernetes Resource Entities

### 1. Kafka Cluster (Strimzi CRD)

**Resource Type**: `Kafka` (apiVersion: kafka.strimzi.io/v1beta2)

**Purpose**: Declarative definition of Kafka broker cluster managed by Strimzi operator

**Key Attributes**:
- `metadata.name`: Cluster identifier (`iss-kafka`)
- `metadata.namespace`: Isolation boundary (`kafka`)
- `spec.kafka.version`: Kafka version (`4.1.1`)
- `spec.kafka.replicas`: Broker count (`1` for local development)
- `spec.kafka.listeners`: Client connection endpoints (PLAINTEXT:9092)
- `spec.kafka.config`: Broker configuration (replication factors, ISR settings)
- `spec.kafka.storage`: Persistence strategy (`ephemeral` for local dev)

**Validation Rules**:
- Version must be 4.1.1 (matches existing Docker Compose setup)
- Replicas must be 1 (resource constraint for local development)
- Replication factors must be 1 (cannot exceed broker count)
- Storage must be ephemeral (acceptable data loss on restart for local dev)

**State Transitions**:
- `NotReady` → `Ready`: Operator successfully provisions broker pod and internal services
- `Ready` → `NotReady`: Broker pod crash, configuration error, or resource exhaustion
- Deletion triggers cascade cleanup of dependent resources (services, pods, PVCs)

**Relationships**:
- Managed by: Strimzi Cluster Operator (watches CRD, reconciles desired state)
- Creates: Kafka broker pods, bootstrap service, per-broker services
- Referenced by: KafkaTopic CRDs, client applications via bootstrap service

---

### 2. Kafka Topic (Strimzi CRD)

**Resource Type**: `KafkaTopic` (apiVersion: kafka.strimzi.io/v1beta2)

**Purpose**: Declarative topic configuration managed by Strimzi Topic Operator

**Key Attributes**:
- `metadata.name`: Topic name (`iss-positions`)
- `metadata.namespace`: Must match Kafka cluster namespace (`kafka`)
- `metadata.labels.strimzi.io/cluster`: Associates topic with cluster (`iss-kafka`)
- `spec.partitions`: Parallelism level (`3`)
- `spec.replicas`: Redundancy factor (`1`)
- `spec.config.retention.ms`: Message retention period (`604800000` = 7 days)
- `spec.config.segment.bytes`: Log segment size (`1073741824` = 1GB)

**Validation Rules**:
- Partition count must be ≥1
- Replicas must equal broker count (1) for local development
- Retention must be positive integer milliseconds
- Label `strimzi.io/cluster` must reference existing Kafka resource

**State Transitions**:
- `NotReady` → `Ready`: Topic created in Kafka cluster with specified configuration
- Configuration changes trigger topic reconfiguration (partition count can only increase)
- Deletion triggers topic deletion in Kafka cluster

**Relationships**:
- Managed by: Strimzi Topic Operator (part of Entity Operator)
- Belongs to: Kafka cluster (specified via label)
- Used by: Producer (write), Consumer (read)

**Message Format** (unchanged from existing system):
```json
{
  "name": "iss",
  "id": 25544,
  "latitude": 40.7128,
  "longitude": -74.0060,
  "altitude": 408.123,
  "velocity": 27500.5,
  "timestamp": 1716700800,
  "visibility": "daylight"
}
```

---

### 3. ConfigMap

**Resource Type**: `ConfigMap` (apiVersion: v1)

**Purpose**: Externalize service configuration from container images

**Key Attributes**:
- `metadata.name`: Configuration identifier (e.g., `producer-config`)
- `metadata.namespace`: Application namespace (`default`)
- `data`: Key-value pairs of environment variables

**Instances**:

#### Producer ConfigMap
```yaml
data:
  KAFKA_BOOTSTRAP_SERVERS: "iss-kafka-kafka-bootstrap.kafka.svc.cluster.local:9092"
  KAFKA_TOPIC: "iss-positions"
  ISS_API_URL: "https://api.wheretheiss.at/v1/satellites/25544"
  POLL_INTERVAL_SECONDS: "10"
  LOG_LEVEL: "INFO"
```

#### Consumer ConfigMap
```yaml
data:
  KAFKA_BOOTSTRAP_SERVERS: "iss-kafka-kafka-bootstrap.kafka.svc.cluster.local:9092"
  KAFKA_TOPIC: "iss-positions"
  KAFKA_GROUP_ID: "iss-consumer-group"
  WEBSOCKET_PORT: "8000"
  LOG_LEVEL: "INFO"
```

#### Frontend ConfigMap
```yaml
data:
  VITE_WS_URL: "ws://localhost:8000/ws/iss"
```

**Validation Rules**:
- Keys must be valid environment variable names (alphanumeric + underscore)
- Values must be strings (numeric values quoted)
- Bootstrap servers must use Kubernetes DNS format for cross-namespace access

**Update Workflow**:
1. Modify ConfigMap YAML file
2. `kubectl apply -f <configmap-file>.yaml`
3. Restart deployment: `kubectl rollout restart deployment/<service-name>`
4. Pods recreate with new configuration

**Relationships**:
- Referenced by: Deployment (via `envFrom.configMapRef`)
- Mounted into: Container environment variables
- Versioning: Changing ConfigMap does not auto-restart pods (manual rollout required)

---

### 4. Deployment

**Resource Type**: `Deployment` (apiVersion: apps/v1)

**Purpose**: Manage stateless application pods with rolling updates and self-healing

**Key Attributes**:
- `metadata.name`: Deployment identifier (e.g., `iss-producer`)
- `spec.replicas`: Desired pod count (`1` for all services in local dev)
- `spec.selector.matchLabels`: Pod template selector
- `spec.template.spec.containers`: Container definitions
- `spec.template.spec.initContainers`: Startup dependency checks
- `spec.template.spec.resources`: Resource requests and limits

**Instances**:

#### ISS Producer Deployment
- **Container Image**: `iss-producer:latest` (built from `services/iss-producer-java`)
- **Init Container**: Wait for Kafka broker readiness
- **Resources**: 512Mi request, 768Mi limit; 500m CPU request, 1000m CPU limit
- **Config Source**: `producer-config` ConfigMap
- **Restart Policy**: Always (automatic restart on crash)

#### ISS Consumer/API Deployment
- **Container Image**: `iss-consumer-api:latest` (built from `services/iss-consumer-api-java`)
- **Init Container**: Wait for Kafka broker readiness
- **Resources**: 512Mi request, 768Mi limit; 500m CPU request, 1000m CPU limit
- **Config Source**: `consumer-config` ConfigMap
- **Readiness Probe**: HTTP GET /ready on port 8000 (ensures Kafka connection before routing traffic)
- **Restart Policy**: Always

#### Frontend Deployment
- **Container Image**: `iss-frontend:latest` (built from `frontend/`)
- **Resources**: 128Mi request, 256Mi limit; 100m CPU request, 500m CPU limit
- **Config Source**: `frontend-config` ConfigMap
- **Restart Policy**: Always

**State Transitions**:
- `Progressing` → `Available`: All replicas running and passing readiness checks
- `Available` → `Progressing`: ConfigMap change + rollout restart triggers new pod creation
- `Available` → `Degraded`: Pod crash, resource exhaustion, or image pull failure

**Relationships**:
- Creates: Pods (managed via ReplicaSet)
- References: ConfigMaps (environment variables), Container images (from Minikube Docker daemon or registry)
- Managed by: Deployment controller (ensures desired state matches actual state)

---

### 5. Service

**Resource Type**: `Service` (apiVersion: v1)

**Purpose**: Stable network endpoint for pod groups, load balancing, and service discovery

**Key Attributes**:
- `metadata.name`: Service DNS name
- `spec.type`: Routing type (`ClusterIP`, `LoadBalancer`)
- `spec.selector`: Pod label selector (routes traffic to matching pods)
- `spec.ports`: Port mappings (protocol, port, targetPort)

**Instances**:

#### Kafka Bootstrap Service (Strimzi-managed)
- **Name**: `iss-kafka-kafka-bootstrap` (auto-generated by Strimzi)
- **Namespace**: `kafka`
- **Type**: ClusterIP (internal only)
- **Port**: 9092 (PLAINTEXT listener)
- **Selector**: Kafka broker pods (managed by Strimzi)
- **DNS**: `iss-kafka-kafka-bootstrap.kafka.svc.cluster.local`

#### Consumer API Service
- **Name**: `iss-consumer-api-service`
- **Namespace**: `default`
- **Type**: ClusterIP (internal, exposed via port-forward or LoadBalancer)
- **Port**: 8000 (HTTP + WebSocket)
- **Selector**: `app: iss-consumer-api`
- **DNS**: `iss-consumer-api-service.default.svc.cluster.local`

#### Frontend Service
- **Name**: `iss-frontend-service`
- **Namespace**: `default`
- **Type**: LoadBalancer (Minikube tunnel provides external IP on localhost)
- **Port**: 80 (Nginx) → maps to 3000 externally via Minikube
- **Selector**: `app: iss-frontend`
- **Access**: `minikube service iss-frontend-service` or `localhost:3000` (via tunnel)

**Routing Behavior**:
- ClusterIP: Only accessible within cluster, stable cluster-internal IP
- LoadBalancer: Minikube provisions external access via `minikube tunnel` or `minikube service`
- Service selects all pods with matching labels (load balances if multiple replicas)

**Relationships**:
- Routes to: Pods matching selector labels
- Discovered by: Kubernetes DNS (CoreDNS)
- Exposed via: Minikube tunnel (LoadBalancer type) or kubectl port-forward

---

## Configuration Schema

### Environment Variables (per service)

#### Producer Service
| Variable | Type | Required | Default | Validation | Description |
|----------|------|----------|---------|------------|-------------|
| `KAFKA_BOOTSTRAP_SERVERS` | String | Yes | - | Hostname:Port format | Kafka broker connection string |
| `KAFKA_TOPIC` | String | Yes | - | Non-empty | Target topic for messages |
| `ISS_API_URL` | String | Yes | - | Valid HTTPS URL | ISS position API endpoint |
| `POLL_INTERVAL_SECONDS` | Integer | No | 10 | >0 | API polling frequency |
| `LOG_LEVEL` | Enum | No | INFO | INFO/DEBUG/WARN/ERROR | Logging verbosity |

#### Consumer Service
| Variable | Type | Required | Default | Validation | Description |
|----------|------|----------|---------|------------|-------------|
| `KAFKA_BOOTSTRAP_SERVERS` | String | Yes | - | Hostname:Port format | Kafka broker connection string |
| `KAFKA_TOPIC` | String | Yes | - | Non-empty | Source topic for messages |
| `KAFKA_GROUP_ID` | String | Yes | - | Non-empty | Consumer group identifier |
| `WEBSOCKET_PORT` | Integer | No | 8000 | 1-65535 | WebSocket server port |
| `LOG_LEVEL` | Enum | No | INFO | INFO/DEBUG/WARN/ERROR | Logging verbosity |

#### Frontend Service
| Variable | Type | Required | Default | Validation | Description |
|----------|------|----------|---------|------------|-------------|
| `VITE_WS_URL` | String | Yes | - | WebSocket URL (ws://) | Consumer API WebSocket endpoint |

---

## Resource Hierarchy

```
Minikube Cluster
├── Namespace: kafka
│   ├── Strimzi Cluster Operator (Deployment)
│   ├── Kafka Cluster (CRD: iss-kafka)
│   │   ├── Kafka Broker Pod (iss-kafka-kafka-0)
│   │   ├── Bootstrap Service (iss-kafka-kafka-bootstrap)
│   │   └── Entity Operator Pod (Topic + User operators)
│   └── KafkaTopic (CRD: iss-positions)
│
└── Namespace: default
    ├── Producer
    │   ├── ConfigMap (producer-config)
    │   ├── Deployment (iss-producer)
    │   │   └── Pod (iss-producer-xyz123)
    │   └── Init Container (wait-for-kafka)
    │
    ├── Consumer/API
    │   ├── ConfigMap (consumer-config)
    │   ├── Deployment (iss-consumer-api)
    │   │   └── Pod (iss-consumer-api-abc456)
    │   ├── Service (iss-consumer-api-service:8000, ClusterIP)
    │   ├── Init Container (wait-for-kafka)
    │   └── Readiness Probe (/ready endpoint)
    │
    └── Frontend
        ├── ConfigMap (frontend-config)
        ├── Deployment (iss-frontend)
        │   └── Pod (iss-frontend-def789)
        └── Service (iss-frontend-service:80, LoadBalancer → localhost:3000)
```

---

## Data Flow

### Message Flow (unchanged from Docker Compose)
1. **Producer** polls ISS API every 10 seconds
2. **Producer** publishes JSON message to `iss-positions` topic (Kafka bootstrap service)
3. **Kafka broker** persists message to partition (ephemeral storage)
4. **Consumer** reads message from topic (consumer group `iss-consumer-group`)
5. **Consumer** broadcasts message via WebSocket to connected clients
6. **Frontend** receives WebSocket message and updates UI

### Network Flow (Kubernetes)
1. **External ISS API** ← Producer pod (via Minikube host network)
2. **Producer pod** → Kafka bootstrap service (`iss-kafka-kafka-bootstrap.kafka:9092`) → Kafka broker pod
3. **Consumer pod** ← Kafka bootstrap service (`iss-kafka-kafka-bootstrap.kafka:9092`) ← Kafka broker pod
4. **Frontend pod** → Consumer API service (`iss-consumer-api-service.default:8000`) → Consumer pod (WebSocket)
5. **Developer browser** → Frontend service (`localhost:3000` via Minikube tunnel/port-forward) → Frontend pod

### Configuration Update Flow
1. Developer edits ConfigMap YAML file (e.g., change `POLL_INTERVAL_SECONDS` to `15`)
2. `kubectl apply -f infrastructure/k8s/producer-configmap.yaml` (updates ConfigMap resource)
3. `kubectl rollout restart deployment/iss-producer` (triggers rolling update)
4. Deployment controller creates new pod with updated environment variables
5. New pod starts, old pod terminates (graceful shutdown)
6. Service routes traffic to new pod once readiness probe passes

---

## Persistence and State

### Ephemeral State (Lost on Restart)
- Kafka message broker logs (stored in pod ephemeral storage)
- Producer/consumer in-memory state
- WebSocket connections (clients must reconnect on pod restart)
- Pod IP addresses (change on each pod restart)

### Persistent State (Survives Restart)
- ConfigMaps (cluster-scoped resources, independent of pod lifecycle)
- Services (stable DNS names and cluster IPs, independent of pod lifecycle)
- Kafka cluster CRD (declarative configuration persisted in Kubernetes API)
- Container images (cached in Minikube Docker daemon or registry)

### State Migration from Docker Compose
- No data migration required (ephemeral Kafka storage in both environments)
- ConfigMap values derived directly from docker-compose.yaml environment variables
- Service names changed (Kafka hostname, DNS format), configs updated accordingly

---

## Validation and Constraints

### Resource Constraints (per research.md)
- Total memory request budget: 3456Mi (fits within 8GB Minikube allocation)
- Total memory limit budget: 5248Mi (peak usage headroom)
- CPU requests: 2300m (2.3 cores reserved)
- CPU limits: 5500m (5.5 cores maximum burst)

### Deployment Constraints
- All deployments set to 1 replica (local development, no horizontal scaling)
- No Horizontal Pod Autoscaler (HPA) configured
- No Pod Disruption Budgets (PDB) — acceptable downtime for local dev
- No network policies — all pods can communicate freely within cluster

### Kafka-Specific Constraints
- Single broker (no high availability)
- Ephemeral storage (data loss on pod restart)
- Replication factor 1 (no redundancy)
- Min ISR 1 (minimum in-sync replicas matches broker count)

---

## Summary

This data model defines the Kubernetes-native resource structure for running the ISS Kafka Tracker locally. Key characteristics:

- **Declarative**: All infrastructure and configuration defined in YAML manifests
- **Isolated**: Kafka infrastructure in `kafka` namespace, applications in `default` namespace
- **Stateless**: All services tolerate pod restarts without data loss concerns
- **Observable**: Readiness probes and logs provide deployment health visibility
- **Configurable**: ConfigMaps separate configuration from code, enable updates without rebuilds

The model maintains functional equivalence with the Docker Compose setup while adopting Kubernetes patterns (CRDs, Services, ConfigMaps) that align with production deployment models.
