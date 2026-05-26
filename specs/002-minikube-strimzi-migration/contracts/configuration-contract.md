# Configuration Contract

**Feature**: 002-minikube-strimzi-migration  
**Date**: 2026-05-26  
**Purpose**: Define ConfigMap structure and environment variable contracts

## Overview

This document specifies the configuration interface for all services in the Kubernetes deployment. Configuration is externalized via Kubernetes ConfigMaps, allowing updates without rebuilding container images.

---

## ConfigMap Pattern

All services follow this pattern:

1. **ConfigMap Resource**: Defines key-value pairs (environment variables)
2. **Deployment Reference**: Deployment spec includes `envFrom.configMapRef`
3. **Container Environment**: Variables injected into container at pod startup
4. **Update Process**: Edit ConfigMap YAML → `kubectl apply` → `kubectl rollout restart`

---

## Producer Service Configuration

### ConfigMap: `producer-config`

**Namespace**: `default`  
**Referenced by**: Deployment `iss-producer`

**Structure**:
```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: producer-config
  namespace: default
data:
  KAFKA_BOOTSTRAP_SERVERS: "iss-kafka-kafka-bootstrap.kafka.svc.cluster.local:9092"
  KAFKA_TOPIC: "iss-positions"
  ISS_API_URL: "https://api.wheretheiss.at/v1/satellites/25544"
  POLL_INTERVAL_SECONDS: "10"
  LOG_LEVEL: "INFO"
```

### Environment Variable Specification

#### `KAFKA_BOOTSTRAP_SERVERS`
- **Type**: String
- **Format**: Comma-separated `hostname:port` pairs
- **Required**: Yes
- **Default**: None
- **Example**: `iss-kafka-kafka-bootstrap.kafka.svc.cluster.local:9092`
- **Validation**: Must be resolvable DNS name(s), port must be 1-65535
- **Purpose**: Kafka broker connection endpoints for producer client

#### `KAFKA_TOPIC`
- **Type**: String
- **Required**: Yes
- **Default**: None
- **Example**: `iss-positions`
- **Validation**: Non-empty, alphanumeric + hyphens/underscores, max 249 chars
- **Purpose**: Target topic for published messages

#### `ISS_API_URL`
- **Type**: String (URL)
- **Required**: Yes
- **Default**: None
- **Example**: `https://api.wheretheiss.at/v1/satellites/25544`
- **Validation**: Valid HTTPS URL, must return JSON response
- **Purpose**: ISS position data source API endpoint

#### `POLL_INTERVAL_SECONDS`
- **Type**: Integer (as string)
- **Required**: No
- **Default**: `10`
- **Range**: 5-300 (5 seconds to 5 minutes)
- **Example**: `15`
- **Validation**: Positive integer, parsed as int in Java
- **Purpose**: Frequency of ISS API polling (seconds between requests)

**Rationale**: 10 seconds balances real-time updates vs API rate limiting

#### `LOG_LEVEL`
- **Type**: Enum (as string)
- **Required**: No
- **Default**: `INFO`
- **Allowed Values**: `DEBUG`, `INFO`, `WARN`, `ERROR`
- **Example**: `DEBUG`
- **Validation**: Case-insensitive enum match
- **Purpose**: Logging verbosity (SLF4J level)

---

## Consumer Service Configuration

### ConfigMap: `consumer-config`

**Namespace**: `default`  
**Referenced by**: Deployment `iss-consumer-api`

**Structure**:
```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: consumer-config
  namespace: default
data:
  KAFKA_BOOTSTRAP_SERVERS: "iss-kafka-kafka-bootstrap.kafka.svc.cluster.local:9092"
  KAFKA_TOPIC: "iss-positions"
  KAFKA_GROUP_ID: "iss-consumer-group"
  WEBSOCKET_PORT: "8000"
  LOG_LEVEL: "INFO"
```

### Environment Variable Specification

#### `KAFKA_BOOTSTRAP_SERVERS`
- **Type**: String
- **Format**: Comma-separated `hostname:port` pairs
- **Required**: Yes
- **Default**: None
- **Example**: `iss-kafka-kafka-bootstrap.kafka.svc.cluster.local:9092`
- **Validation**: Must be resolvable DNS name(s), port must be 1-65535
- **Purpose**: Kafka broker connection endpoints for consumer client

#### `KAFKA_TOPIC`
- **Type**: String
- **Required**: Yes
- **Default**: None
- **Example**: `iss-positions`
- **Validation**: Non-empty, topic must exist (consumer will fail if not)
- **Purpose**: Source topic for consumed messages

#### `KAFKA_GROUP_ID`
- **Type**: String
- **Required**: Yes
- **Default**: None
- **Example**: `iss-consumer-group`
- **Validation**: Non-empty, alphanumeric + hyphens/underscores
- **Purpose**: Consumer group identifier for offset tracking

**Important**: Changing this value resets consumer offset (starts from latest, not earliest)

#### `WEBSOCKET_PORT`
- **Type**: Integer (as string)
- **Required**: No
- **Default**: `8000`
- **Range**: 1024-65535 (unprivileged ports)
- **Example**: `9000`
- **Validation**: Positive integer, must match Service port and readiness probe
- **Purpose**: TCP port for WebSocket server binding

**Note**: Changing this requires updating Service YAML and Deployment readiness probe

#### `LOG_LEVEL`
- **Type**: Enum (as string)
- **Required**: No
- **Default**: `INFO`
- **Allowed Values**: `DEBUG`, `INFO`, `WARN`, `ERROR`
- **Example**: `WARN`
- **Validation**: Case-insensitive enum match
- **Purpose**: Logging verbosity (SLF4J level)

---

## Frontend Service Configuration

### ConfigMap: `frontend-config`

**Namespace**: `default`  
**Referenced by**: Deployment `iss-frontend`

**Structure**:
```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: frontend-config
  namespace: default
data:
  VITE_WS_URL: "ws://localhost:8000/ws/iss"
```

### Environment Variable Specification

#### `VITE_WS_URL`
- **Type**: String (WebSocket URL)
- **Required**: Yes
- **Default**: None
- **Example**: `ws://localhost:8000/ws/iss`
- **Validation**: Valid WebSocket URL (ws:// or wss://), must be accessible from user's browser
- **Purpose**: Consumer API WebSocket endpoint for frontend connection

**Important Considerations**:

1. **Build-Time Embedding**: Vite embeds environment variables starting with `VITE_` into the JavaScript bundle at build time
2. **Deployment Mismatch**: ConfigMap value must match how frontend is accessed (localhost for local dev, cluster DNS for in-cluster access)
3. **External Access Required**: Frontend runs in user's browser (outside cluster), so `ws://localhost:8000/ws/iss` assumes `kubectl port-forward service/iss-consumer-api-service 8000:8000` is active
4. **Future Enhancement**: Use relative URL (`/ws/iss`) and proxy requests through frontend service to consumer API

**Local Development Value**:
```
VITE_WS_URL: "ws://localhost:8000/ws/iss"
```

**In-Cluster Access** (if frontend served from cluster):
```
VITE_WS_URL: "ws://iss-consumer-api-service.default.svc.cluster.local:8000/ws/iss"
```

**Production** (with Ingress):
```
VITE_WS_URL: "wss://iss-tracker.example.com/api/ws/iss"
```

---

## Configuration Update Workflow

### Procedure

1. **Edit ConfigMap YAML** file locally:
   ```bash
   vi infrastructure/k8s/producer-configmap.yaml
   # Change POLL_INTERVAL_SECONDS from "10" to "15"
   ```

2. **Apply updated ConfigMap**:
   ```bash
   kubectl apply -f infrastructure/k8s/producer-configmap.yaml
   ```

3. **Verify ConfigMap updated**:
   ```bash
   kubectl get configmap producer-config -o yaml
   ```

4. **Restart Deployment** (required - ConfigMap changes don't auto-propagate):
   ```bash
   kubectl rollout restart deployment/iss-producer
   ```

5. **Verify pod restart**:
   ```bash
   kubectl get pods -l app=iss-producer -w
   # Wait for new pod Running + Ready
   ```

6. **Validate configuration in pod**:
   ```bash
   kubectl exec deployment/iss-producer -- env | grep POLL_INTERVAL_SECONDS
   # Should output: POLL_INTERVAL_SECONDS=15
   ```

### Downtime Considerations

- **Rolling Update**: New pod starts before old pod terminates (brief overlap, minimal downtime)
- **Producer**: Short interruption in ISS API polling (acceptable, next update catches up)
- **Consumer**: WebSocket connections drop during restart (clients auto-reconnect)
- **Frontend**: No downtime (static files already served to browser)

---

## Configuration Validation

### At Deployment Time (Init Containers)

**Producer Init Container** checks Kafka connectivity:
```yaml
initContainers:
- name: wait-for-kafka
  image: busybox:1.36
  command: ['sh', '-c', 'until nc -z iss-kafka-kafka-bootstrap.kafka.svc.cluster.local 9092; do echo waiting for kafka; sleep 2; done']
```

**Effect**: Pod does not start until Kafka broker is reachable (validates `KAFKA_BOOTSTRAP_SERVERS`)

### At Runtime (Application Startup)

**Producer Validation**:
- Parse `POLL_INTERVAL_SECONDS` as integer (exit if invalid)
- Validate `ISS_API_URL` format (exit if malformed)
- Test Kafka connection (retry with backoff, exit if persistent failure)
- Test ISS API HTTP GET (warn but continue if transient failure)

**Consumer Validation**:
- Parse `WEBSOCKET_PORT` as integer (exit if invalid)
- Validate `KAFKA_BOOTSTRAP_SERVERS` reachable (exit if not)
- Validate `KAFKA_TOPIC` exists (exit if not found after timeout)
- Bind WebSocket server to port (exit if port already in use)

**Readiness Probe** (`/ready` endpoint):
- Returns 200 only after Kafka connection established
- Kubernetes does not route traffic until probe passes

### Schema Validation (Future Enhancement)

**Option**: Use Kubernetes ValidatingWebhookConfiguration to validate ConfigMap structure before apply

**Benefits**:
- Catch typos and invalid values at `kubectl apply` time
- Prevent bad configurations from being applied
- Document validation rules as code (JSONSchema)

**Not Implemented**: Out of scope for Phase 1 (manual validation sufficient for local dev)

---

## Secrets Management

### Current State: No Secrets

**Rationale**:
- ISS API is public (no authentication)
- Kafka uses PLAINTEXT listener (no TLS, no auth)
- All configuration is non-sensitive

### Future: If Secrets Needed

**Scenario 1**: ISS API adds API key requirement

**Migration**:
```yaml
# Create Secret
apiVersion: v1
kind: Secret
metadata:
  name: producer-secrets
stringData:
  ISS_API_KEY: "your-secret-key-here"

# Update Deployment
envFrom:
- configMapRef:
    name: producer-config
- secretRef:
    name: producer-secrets  # Add secret reference
```

**Scenario 2**: Kafka enables SASL authentication

**Migration**:
```yaml
# Create Secret for Kafka credentials
apiVersion: v1
kind: Secret
metadata:
  name: kafka-credentials
stringData:
  KAFKA_SASL_USERNAME: "producer-user"
  KAFKA_SASL_PASSWORD: "secure-password"
```

**Best Practices**:
- Never commit secrets to git (use `.gitignore` for Secret YAML, or use Sealed Secrets)
- Use RBAC to restrict Secret access
- Rotate secrets periodically

---

## ConfigMap Size Limits

**Kubernetes Limit**: 1 MiB per ConfigMap (etcd limitation)

**Current Usage**:
- Producer config: ~250 bytes
- Consumer config: ~280 bytes
- Frontend config: ~60 bytes

**Headroom**: 99.97% unused (ample space for future additions)

---

## Cross-Environment Configuration Strategy

### Local Development (Minikube)
- ConfigMaps hardcoded for local environment (Kafka DNS, localhost WebSocket)
- Manual `kubectl apply` workflow

### Staging/Production (Future)
- ConfigMaps templated with environment-specific values (Helm, Kustomize)
- CI/CD pipeline applies appropriate ConfigMap per environment
- Example: `VITE_WS_URL` differs by environment (localhost vs ingress hostname)

**Recommendation**: Use Kustomize overlays:
```
infrastructure/k8s/
├── base/
│   ├── producer-deployment.yaml
│   └── producer-configmap.yaml  # Default values
└── overlays/
    ├── local/
    │   └── kustomization.yaml   # Minikube overrides
    └── production/
        └── kustomization.yaml   # Production overrides
```

---

## Contract Version History

| Version | Date | Changes | Compatibility |
|---------|------|---------|---------------|
| 1.0 | 2026-05-26 | Initial Kubernetes migration | ConfigMap values match docker-compose.yaml environment variables |

**Breaking Change Policy**:
- Removing environment variables: Requires major version bump, deprecation notice
- Renaming environment variables: Requires major version bump
- Adding optional variables: Minor version bump
- Changing default values: Minor version bump (document in release notes)
