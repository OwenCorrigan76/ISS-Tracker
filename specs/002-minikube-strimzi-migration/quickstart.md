# Quickstart Guide: ISS Tracker on Minikube with Strimzi

**Feature**: 002-minikube-strimzi-migration  
**Date**: 2026-05-26  
**Audience**: Developers

## Overview

This guide helps you set up and run the ISS Real-Time Tracker in a local Kubernetes environment using Minikube and Strimzi Operator. The complete stack runs in Kubernetes with declarative infrastructure management.

## Prerequisites

### Required Software

| Tool | Minimum Version | Purpose | Installation |
|------|-----------------|---------|--------------|
| Minikube | 1.30+ | Local Kubernetes cluster | https://minikube.sigs.k8s.io/docs/start/ |
| kubectl | 1.28+ | Kubernetes CLI | https://kubernetes.io/docs/tasks/tools/ |
| Docker | 24.0+ | Container runtime (Minikube driver) | https://docs.docker.com/get-docker/ |
| Git | 2.30+ | Version control | https://git-scm.com/downloads |

### Optional Tools

| Tool | Purpose | Installation |
|------|---------|--------------|
| k9s | Terminal UI for Kubernetes | `brew install k9s` (macOS) |
| kubectx/kubens | Context and namespace switching | `brew install kubectx` (macOS) |
| stern | Multi-pod log tailing | `brew install stern` (macOS) |

### System Requirements

- **RAM**: 8GB minimum (4GB allocated to Minikube)
- **CPU**: 4 cores recommended (2 cores allocated to Minikube)
- **Disk**: 10GB free space
- **Network**: Internet access for container images and ISS API

---

## Quick Start (10 minutes)

### 1. Clone Repository

```bash
# Clone the repository
git clone <repository-url>
cd iss-kafka-tracker

# Checkout feature branch
git checkout 002-minikube-strimzi-migration
```

### 2. Start Minikube Cluster

```bash
# Start Minikube with sufficient resources
./infrastructure/scripts/minikube-setup.sh

# Verify cluster is running
kubectl cluster-info
kubectl get nodes
```

**What This Does**:
- Starts Minikube with Docker driver (4 CPUs, 8GB RAM)
- Enables ingress addon
- Configures kubectl context

**Expected Output**:
```
✓ minikube v1.32.0 on Darwin 14.0
✓ Using the docker driver
✓ Starting control plane node minikube in cluster minikube
✓ minikube 1.32.0 is available! Download it: https://github.com/kubernetes/minikube/releases/tag/v1.32.0
✓ Done! kubectl is now configured to use "minikube" cluster
```

### 3. Install Strimzi Operator

```bash
# Install Strimzi Kafka operator
./infrastructure/scripts/strimzi-install.sh

# Verify operator is running
kubectl get pods -n kafka -w
# Wait for strimzi-cluster-operator-* pod to be Running
```

**What This Does**:
- Creates `kafka` namespace
- Installs Strimzi CRDs (Kafka, KafkaTopic, KafkaUser)
- Deploys Strimzi Cluster Operator

**Expected Output**:
```
namespace/kafka created
customresourcedefinition.apiextensions.k8s.io/kafkas.kafka.strimzi.io created
...
deployment.apps/strimzi-cluster-operator created
```

### 4. Deploy Full Stack

```bash
# Deploy Kafka cluster and application services
./infrastructure/scripts/deploy-all.sh

# Watch deployment progress
kubectl get pods -w
```

**What This Does**:
- Creates Kafka cluster (iss-kafka) via Strimzi CRD
- Creates KafkaTopic (iss-positions)
- Deploys producer, consumer/API, and frontend services
- Waits for all pods to be Ready

**Expected Timeline**:
- Kafka cluster: 2-3 minutes
- Application services: 1-2 minutes
- **Total**: ~5 minutes for first deployment

### 5. Access the Application

```bash
# Option 1: Minikube service (recommended for beginners)
minikube service iss-frontend-service
# Opens browser automatically to frontend

# Option 2: Port forwarding (alternative)
kubectl port-forward service/iss-consumer-api-service 8000:8000 &
kubectl port-forward service/iss-frontend-service 3000:80 &
# Then open http://localhost:3000 in browser
```

**Expected Result**:
- Browser shows ISS tracker dashboard
- Live position updates every 10 seconds
- Map displays ISS location

### 6. Verify Services

```bash
# Check all pods are running
kubectl get pods

# Expected output:
# NAME                                READY   STATUS    RESTARTS   AGE
# iss-producer-*                      1/1     Running   0          2m
# iss-consumer-api-*                  1/1     Running   0          2m
# iss-frontend-*                      1/1     Running   0          2m

# Check Kafka cluster
kubectl get kafka -n kafka

# Expected output:
# NAME        DESIRED KAFKA REPLICAS   DESIRED ZK REPLICAS   READY
# iss-kafka   1                                              True

# Check topic exists
kubectl get kafkatopic -n kafka

# Expected output:
# NAME            CLUSTER     PARTITIONS   REPLICATION FACTOR   READY
# iss-positions   iss-kafka   3            1                    True
```

### 7. View Logs

```bash
# All pods
kubectl logs -f deployment/iss-producer
kubectl logs -f deployment/iss-consumer-api
kubectl logs -f deployment/iss-frontend

# Or use stern for multi-pod logs
stern iss-
```

### 8. Stop Services

```bash
# Delete all application resources (keeps Kafka and Strimzi)
./infrastructure/scripts/cleanup.sh

# Or delete everything including Minikube cluster
minikube delete
```

---

## Development Workflows

### Rebuilding Services After Code Changes

When you modify service code:

```bash
# Navigate to service directory
cd services/iss-producer-java

# Build Docker image in Minikube's Docker daemon
eval $(minikube docker-env)
docker build -t iss-producer:latest .

# Restart deployment to use new image
kubectl rollout restart deployment/iss-producer

# Watch rollout
kubectl rollout status deployment/iss-producer
```

**Important**: Use `eval $(minikube docker-env)` to build images inside Minikube's Docker daemon (avoids image pull issues)

### Updating Configuration

```bash
# Edit ConfigMap
vi infrastructure/k8s/producer-configmap.yaml
# Change POLL_INTERVAL_SECONDS from "10" to "15"

# Apply updated ConfigMap
kubectl apply -f infrastructure/k8s/producer-configmap.yaml

# Restart deployment to pick up changes
kubectl rollout restart deployment/iss-producer

# Verify new configuration
kubectl exec deployment/iss-producer -- env | grep POLL_INTERVAL
```

### Individual Service Restart

```bash
# Restart just the producer
kubectl rollout restart deployment/iss-producer

# Restart consumer API
kubectl rollout restart deployment/iss-consumer-api

# Restart frontend
kubectl rollout restart deployment/iss-frontend
```

### Viewing Service Details

```bash
# Describe pod (shows events, resource usage)
kubectl describe pod <pod-name>

# Get pod YAML
kubectl get pod <pod-name> -o yaml

# Execute command in pod
kubectl exec -it deployment/iss-producer -- /bin/sh

# Check resource usage
kubectl top pods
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

```bash
# Exec into Kafka broker pod
kubectl exec -n kafka iss-kafka-kafka-0 -- bin/kafka-console-consumer.sh \
  --bootstrap-server localhost:9092 \
  --topic iss-positions \
  --from-beginning \
  --max-messages 5

# You should see ISS position JSON messages
```

#### 3. Test WebSocket Connection

```bash
# Install wscat if not already installed
npm install -g wscat

# Port-forward consumer API
kubectl port-forward service/iss-consumer-api-service 8000:8000

# Connect to WebSocket (in another terminal)
wscat -c ws://localhost:8000/ws/iss

# You should receive:
# 1. connection_ack message immediately
# 2. position_update messages every 10 seconds
```

#### 4. Test Health Endpoints

```bash
# Port-forward consumer API
kubectl port-forward service/iss-consumer-api-service 8000:8000

# Consumer/API health
curl http://localhost:8000/health | jq

# Consumer/API readiness
curl http://localhost:8000/ready | jq

# Expected: {"status": "ok"}
```

### Automated Testing

#### Run Unit Tests

```bash
# Producer tests
cd services/iss-producer-java
./mvnw test

# Consumer/API tests
cd services/iss-consumer-api-java
./mvnw test

# Frontend tests
cd frontend
npm test
```

#### Integration Tests Against Kubernetes

```bash
# Ensure services are running
kubectl get pods

# Port-forward consumer API
kubectl port-forward service/iss-consumer-api-service 8000:8000 &

# Run integration test suite
pytest tests/integration/ -v

# Expected: Tests verify end-to-end message flow
```

---

## Troubleshooting

### Common Issues

#### 1. Minikube Won't Start

**Symptom**: `minikube start` fails with driver or resource errors

**Solutions**:
```bash
# Check Docker is running
docker ps

# Delete and recreate cluster
minikube delete
minikube start --cpus=4 --memory=8192 --driver=docker

# If still failing, try different driver
minikube start --cpus=4 --memory=8192 --driver=hyperkit  # macOS
minikube start --cpus=4 --memory=8192 --driver=kvm2      # Linux
```

#### 2. Pods Stuck in Pending State

**Symptom**: `kubectl get pods` shows pods in Pending status

**Diagnosis**:
```bash
# Describe pod to see events
kubectl describe pod <pod-name>

# Look for:
# - "Insufficient memory" → Increase Minikube memory
# - "Image pull errors" → Check Docker daemon configuration
```

**Solutions**:
```bash
# Increase Minikube resources
minikube delete
minikube start --cpus=4 --memory=12288  # 12GB instead of 8GB

# Or reduce resource requests in Deployment YAMLs
```

#### 3. Kafka Cluster Not Ready

**Symptom**: `kubectl get kafka -n kafka` shows `READY: False`

**Diagnosis**:
```bash
# Check operator logs
kubectl logs -n kafka deployment/strimzi-cluster-operator

# Check Kafka pod events
kubectl describe pod -n kafka iss-kafka-kafka-0
```

**Solutions**:
```bash
# Wait longer (Kafka takes 2-3 minutes to start)
kubectl wait kafka/iss-kafka --for=condition=Ready --timeout=300s -n kafka

# If persistent failure, check resource limits
kubectl get pod -n kafka iss-kafka-kafka-0 -o yaml | grep -A5 resources
```

#### 4. Producer Not Publishing Messages

**Symptom**: Producer logs show no API polling or Kafka errors

**Diagnosis**:
```bash
# Check producer logs
kubectl logs -f deployment/iss-producer

# Look for:
# - "NoBrokersAvailable" → Kafka not ready
# - "UnknownHostException" → DNS/network issue
# - HTTP errors → ISS API issue
```

**Solutions**:
```bash
# Verify Kafka is ready
kubectl get kafka -n kafka iss-kafka

# Check Kafka DNS resolution from producer pod
kubectl exec deployment/iss-producer -- nslookup iss-kafka-kafka-bootstrap.kafka.svc.cluster.local

# Restart producer after Kafka is ready
kubectl rollout restart deployment/iss-producer
```

#### 5. Frontend Can't Connect to WebSocket

**Symptom**: Browser console shows "WebSocket connection failed"

**Diagnosis**:
```bash
# Check consumer API is running
kubectl get pods -l app=iss-consumer-api

# Check port-forward is active
ps aux | grep kubectl | grep port-forward

# Test WebSocket endpoint
wscat -c ws://localhost:8000/ws/iss
```

**Solutions**:
```bash
# Ensure port-forward is running
kubectl port-forward service/iss-consumer-api-service 8000:8000

# Or use Minikube service
minikube service iss-consumer-api-service --url
# Update VITE_WS_URL in frontend-config ConfigMap to returned URL
```

#### 6. Image Pull Errors (ImagePullBackOff)

**Symptom**: Pods stuck in `ImagePullBackOff` or `ErrImagePull`

**Diagnosis**:
```bash
kubectl describe pod <pod-name> | grep -A10 Events
# Look for "Failed to pull image" or "manifest unknown"
```

**Solutions**:
```bash
# Build images in Minikube's Docker daemon
eval $(minikube docker-env)

# Rebuild all service images
cd services/iss-producer-java && docker build -t iss-producer:latest .
cd services/iss-consumer-api-java && docker build -t iss-consumer-api:latest .
cd frontend && docker build -t iss-frontend:latest .

# Update Deployments to use imagePullPolicy: Never
kubectl set image deployment/iss-producer iss-producer=iss-producer:latest
kubectl patch deployment iss-producer -p '{"spec":{"template":{"spec":{"containers":[{"name":"iss-producer","imagePullPolicy":"Never"}]}}}}'
```

---

## Advanced Topics

### Minikube Addons

```bash
# List available addons
minikube addons list

# Enable metrics-server (for kubectl top)
minikube addons enable metrics-server

# Enable dashboard
minikube addons enable dashboard
minikube dashboard  # Opens Kubernetes dashboard in browser
```

### Kafka Topic Management

```bash
# List topics
kubectl exec -n kafka iss-kafka-kafka-0 -- bin/kafka-topics.sh \
  --bootstrap-server localhost:9092 --list

# Describe topic
kubectl exec -n kafka iss-kafka-kafka-0 -- bin/kafka-topics.sh \
  --bootstrap-server localhost:9092 \
  --describe --topic iss-positions

# Change retention (via KafkaTopic CRD)
kubectl edit kafkatopic -n kafka iss-positions
# Modify spec.config.retention.ms, save
```

### Consumer Group Monitoring

```bash
# List consumer groups
kubectl exec -n kafka iss-kafka-kafka-0 -- bin/kafka-consumer-groups.sh \
  --bootstrap-server localhost:9092 --list

# Describe consumer group (shows lag)
kubectl exec -n kafka iss-kafka-kafka-0 -- bin/kafka-consumer-groups.sh \
  --bootstrap-server localhost:9092 \
  --describe --group iss-consumer-group
```

### Resource Monitoring

```bash
# View pod resource usage
kubectl top pods

# View node resource usage
kubectl top nodes

# Stream pod metrics
watch kubectl top pods
```

### Persistent Logging (Future)

```bash
# Install Loki stack (optional)
helm repo add grafana https://grafana.github.io/helm-charts
helm install loki grafana/loki-stack --namespace logging --create-namespace

# View logs in Grafana
minikube service loki-grafana --namespace logging
```

---

## Environment Configuration

### Environment Variables

#### Producer Service

| Variable | Default | Description |
|----------|---------|-------------|
| `KAFKA_BOOTSTRAP_SERVERS` | `iss-kafka-kafka-bootstrap.kafka.svc.cluster.local:9092` | Kafka broker address |
| `KAFKA_TOPIC` | `iss-positions` | Topic to publish to |
| `ISS_API_URL` | `https://api.wheretheiss.at/v1/satellites/25544` | ISS API endpoint |
| `POLL_INTERVAL_SECONDS` | `10` | API polling interval |
| `LOG_LEVEL` | `INFO` | Logging verbosity |

#### Consumer/API Service

| Variable | Default | Description |
|----------|---------|-------------|
| `KAFKA_BOOTSTRAP_SERVERS` | `iss-kafka-kafka-bootstrap.kafka.local:9092` | Kafka broker address |
| `KAFKA_TOPIC` | `iss-positions` | Topic to consume from |
| `KAFKA_GROUP_ID` | `iss-consumer-group` | Consumer group ID |
| `WEBSOCKET_PORT` | `8000` | WebSocket server port |
| `LOG_LEVEL` | `INFO` | Logging verbosity |

#### Frontend

| Variable | Default | Description |
|----------|---------|-------------|
| `VITE_WS_URL` | `ws://localhost:8000/ws/iss` | WebSocket endpoint URL |

### Override with ConfigMaps

All configuration is in ConfigMaps (`infrastructure/k8s/*-configmap.yaml`). Edit and apply to update:

```bash
vi infrastructure/k8s/producer-configmap.yaml
kubectl apply -f infrastructure/k8s/producer-configmap.yaml
kubectl rollout restart deployment/iss-producer
```

---

## Performance Tuning

### Local Development (Resource Constrained)

If running on 8GB RAM machine:

```bash
# Reduce Kafka broker memory
kubectl edit kafka -n kafka iss-kafka
# Set spec.kafka.jvmOptions: "-Xmx512m -Xms512m"

# Reduce service replicas (already 1, no action needed)
```

### Production-Like Testing

To test with higher load:

```bash
# Increase Minikube resources
minikube delete
minikube start --cpus=6 --memory=16384

# Scale services (if testing multi-replica behavior)
kubectl scale deployment/iss-producer --replicas=2

# Load test WebSocket connections
artillery quick --count 100 --num 10 ws://localhost:8000/ws/iss
```

---

## Next Steps

Once you have the application running in Minikube:

1. **Explore Kubernetes Basics**: Learn about Deployments, Services, ConfigMaps
2. **Experiment with Scaling**: Try scaling deployments up/down
3. **Monitor with Grafana**: Set up Prometheus + Grafana for metrics
4. **Deploy to Cloud**: Migrate to AKS, EKS, or GKE for production testing
5. **CI/CD Integration**: Automate deployment with GitHub Actions

---

## Additional Resources

- **Feature Specification**: [spec.md](spec.md)
- **Implementation Plan**: [plan.md](plan.md)
- **Data Model**: [data-model.md](data-model.md)
- **API Contracts**: [contracts/](contracts/)
- **Minikube Documentation**: https://minikube.sigs.k8s.io/docs/
- **Strimzi Documentation**: https://strimzi.io/docs/
- **Kubernetes Documentation**: https://kubernetes.io/docs/

---

## Support

For issues or questions:

1. Check troubleshooting section above
2. View service logs: `kubectl logs -f deployment/<service-name>`
3. Check pod events: `kubectl describe pod <pod-name>`
4. Consult contracts: [contracts/](contracts/)
5. Review feature specification: [spec.md](spec.md)

---

## Comparison: Docker Compose vs Kubernetes

| Aspect | Docker Compose | Kubernetes (Minikube + Strimzi) |
|--------|----------------|----------------------------------|
| **Startup** | `docker-compose up` | `./scripts/deploy-all.sh` |
| **Startup Time** | ~60 seconds | ~3-5 minutes (first time), ~2 minutes (subsequent) |
| **Configuration** | docker-compose.yaml | ConfigMaps + Deployment YAMLs |
| **Service Discovery** | Container names (kafka, iss-consumer-api) | Kubernetes DNS (iss-kafka-kafka-bootstrap.kafka.svc.cluster.local) |
| **Logs** | `docker-compose logs -f <service>` | `kubectl logs -f deployment/<service>` |
| **Health Checks** | `docker-compose ps` | `kubectl get pods` |
| **Config Updates** | Edit docker-compose.yaml, `docker-compose up -d` | Edit ConfigMap, `kubectl apply`, `kubectl rollout restart` |
| **Cleanup** | `docker-compose down` | `./scripts/cleanup.sh` or `minikube delete` |
| **Networking** | Bridge network, port mapping | Services, DNS, LoadBalancer/NodePort |
| **Resource Limits** | Docker container limits | Kubernetes resource requests/limits |
| **Production Similarity** | Low | High (same patterns as cloud K8s) |

**Recommendation**: Use Docker Compose for quick local testing, Kubernetes for production-like development and team collaboration.
