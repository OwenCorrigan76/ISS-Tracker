# ISS Tracker - Kubernetes Deployment Guide

This directory contains Kubernetes manifests for deploying the ISS Real-Time Tracker application.

## Prerequisites

- Kubernetes cluster (1.28+)
- kubectl configured to access your cluster
- Strimzi Kafka Operator installed
- Nginx Ingress Controller (for ingress)
- Optional: cert-manager for TLS certificates

## Architecture

The application consists of:

- **Kafka Cluster**: 3-node Kafka cluster via Strimzi
- **ISS Producer**: 1 replica (polls ISS API every 10 seconds)
- **ISS Consumer/API**: 2-5 replicas (HPA enabled, WebSocket server)
- **Frontend**: 2 replicas (Nginx serving React SPA)

## Deployment Steps

### 1. Install Strimzi Operator

```bash
# Create namespace for Strimzi
kubectl create namespace kafka

# Install Strimzi operator
kubectl create -f 'https://strimzi.io/install/latest?namespace=kafka' -n kafka

# Wait for operator to be ready
kubectl wait --for=condition=ready pod -l name=strimzi-cluster-operator -n kafka --timeout=300s
```

### 2. Deploy Kafka Cluster

```bash
# Deploy Kafka cluster and topic
kubectl apply -f kafka/kafka-cluster.yaml
kubectl apply -f kafka/kafka-topic.yaml

# Wait for Kafka to be ready (can take 3-5 minutes)
kubectl wait kafka/iss-tracker-cluster --for=condition=Ready --timeout=300s -n default
```

### 3. Build and Push Docker Images

Build all service images:

```bash
# Navigate to project root
cd ..

# Build producer image
docker build -t iss-producer:latest ./services/iss-producer

# Build consumer-api image
docker build -t iss-consumer-api:latest ./services/iss-consumer-api

# Build frontend image
docker build -t iss-frontend:latest ./frontend

# Tag for your registry (replace with your registry URL)
docker tag iss-producer:latest your-registry/iss-producer:latest
docker tag iss-consumer-api:latest your-registry/iss-consumer-api:latest
docker tag iss-frontend:latest your-registry/iss-frontend:latest

# Push to registry
docker push your-registry/iss-producer:latest
docker push your-registry/iss-consumer-api:latest
docker push your-registry/iss-frontend:latest
```

**Note**: Update image names in deployment manifests to match your registry.

### 4. Deploy Application Services

```bash
# Deploy configuration
kubectl apply -f kubernetes/configmap.yaml

# Deploy services
kubectl apply -f kubernetes/iss-producer-deployment.yaml
kubectl apply -f kubernetes/iss-consumer-api-deployment.yaml
kubectl apply -f kubernetes/frontend-deployment.yaml

# Deploy HPA for consumer-api
kubectl apply -f kubernetes/hpa.yaml

# Deploy ingress
kubectl apply -f kubernetes/ingress.yaml
```

### 5. Verify Deployment

```bash
# Check all pods are running
kubectl get pods

# Check services
kubectl get svc

# Check HPA status
kubectl get hpa

# Check ingress
kubectl get ingress

# View logs
kubectl logs -f deployment/iss-producer
kubectl logs -f deployment/iss-consumer-api
kubectl logs -f deployment/iss-frontend
```

## Configuration

### Environment Variables

Edit `kubernetes/configmap.yaml` to modify configuration:

- `KAFKA_BOOTSTRAP_SERVERS`: Kafka broker addresses
- `KAFKA_TOPIC`: Topic name for position updates
- `POLL_INTERVAL_SECONDS`: How often to poll ISS API
- `LOG_LEVEL`: Logging verbosity (DEBUG, INFO, WARNING, ERROR)

### Resource Limits

Adjust resource requests/limits in deployment manifests:

**Producer**:
- Requests: 128Mi memory, 100m CPU
- Limits: 256Mi memory, 200m CPU

**Consumer/API**:
- Requests: 256Mi memory, 200m CPU
- Limits: 512Mi memory, 500m CPU
- HPA: 2-5 replicas based on CPU/memory

**Frontend**:
- Requests: 64Mi memory, 50m CPU
- Limits: 128Mi memory, 100m CPU

### Ingress / Domain

Update `kubernetes/ingress.yaml`:

1. Replace `iss-tracker.example.com` with your domain
2. Configure TLS if needed (uncomment TLS section)
3. Ensure Nginx Ingress Controller is installed

## Monitoring

### Health Checks

- Producer: `http://iss-producer:8001/health`, `/ready`
- Consumer/API: `http://iss-consumer-api:8000/health`, `/ready`
- Frontend: `http://iss-frontend:80/health`

### Metrics

Consumer/API exposes Prometheus metrics:

```bash
# Access metrics endpoint
kubectl port-forward svc/iss-consumer-api 8000:8000
curl http://localhost:8000/metrics
```

### Logs

```bash
# Stream logs from all pods
kubectl logs -f -l app=iss-producer
kubectl logs -f -l app=iss-consumer-api
kubectl logs -f -l app=iss-frontend
```

## Scaling

### Manual Scaling

```bash
# Scale consumer-api
kubectl scale deployment iss-consumer-api --replicas=3

# Scale frontend
kubectl scale deployment iss-frontend --replicas=3
```

### Auto-Scaling (HPA)

HPA automatically scales consumer-api based on:
- CPU utilization > 70%
- Memory utilization > 80%

Monitor HPA:

```bash
# Watch HPA status
kubectl get hpa iss-consumer-api-hpa --watch

# Describe HPA for details
kubectl describe hpa iss-consumer-api-hpa
```

## Troubleshooting

### Pods Not Starting

```bash
# Describe pod to see events
kubectl describe pod <pod-name>

# Check container logs
kubectl logs <pod-name> -c <container-name>

# Check if images are accessible
kubectl describe pod <pod-name> | grep -A5 "Events"
```

### Kafka Connection Issues

```bash
# Check Kafka cluster status
kubectl get kafka

# Check Kafka broker logs
kubectl logs -l strimzi.io/name=iss-tracker-cluster-kafka -n default

# Verify topic exists
kubectl get kafkatopic
```

### WebSocket Connection Failures

```bash
# Check ingress configuration
kubectl describe ingress iss-tracker-ingress

# Ensure WebSocket annotations are present
kubectl get ingress iss-tracker-ingress -o yaml | grep websocket

# Test WebSocket endpoint directly
kubectl port-forward svc/iss-consumer-api 8000:8000
# Then test: ws://localhost:8000/ws/iss
```

### HPA Not Scaling

```bash
# Check metrics server is installed
kubectl get apiservice v1beta1.metrics.k8s.io

# Check HPA status
kubectl describe hpa iss-consumer-api-hpa

# View current metrics
kubectl get hpa iss-consumer-api-hpa -o yaml
```

## Upgrading

### Update Application

```bash
# Build new images with updated tag
docker build -t your-registry/iss-producer:v1.1.0 ./services/iss-producer

# Update deployment to use new image
kubectl set image deployment/iss-producer iss-producer=your-registry/iss-producer:v1.1.0

# Monitor rollout
kubectl rollout status deployment/iss-producer
```

### Rollback

```bash
# Rollback to previous version
kubectl rollout undo deployment/iss-producer

# Rollback to specific revision
kubectl rollout undo deployment/iss-producer --to-revision=2

# View rollout history
kubectl rollout history deployment/iss-producer
```

## Cleanup

```bash
# Delete application
kubectl delete -f kubernetes/

# Delete Kafka resources
kubectl delete -f kafka/

# Delete Strimzi operator (if needed)
kubectl delete -f 'https://strimzi.io/install/latest?namespace=kafka' -n kafka
kubectl delete namespace kafka
```

## Production Considerations

### High Availability

- Kafka cluster: 3+ brokers with replication factor 3
- Consumer/API: 3+ replicas across multiple nodes
- Frontend: 2+ replicas across multiple nodes
- Use pod anti-affinity to spread replicas across nodes

### Security

- Enable SASL/TLS for Kafka (see `kafka/kafka-user.yaml`)
- Use TLS for ingress (configure cert-manager)
- Network policies to restrict traffic
- Use secrets for sensitive configuration
- Enable pod security policies/standards

### Monitoring

- Install Prometheus Operator
- Create ServiceMonitor for consumer-api metrics
- Set up Grafana dashboards
- Configure alerts for pod failures, high CPU, memory

### Backup & Disaster Recovery

- Kafka topics are transient (1-hour retention)
- Configuration stored in git (infrastructure as code)
- No persistent data to backup
- Document DR runbooks

## Support

For issues or questions:
- Check logs: `kubectl logs -l app=<service-name>`
- Review events: `kubectl get events --sort-by='.lastTimestamp'`
- Consult main README.md in project root
