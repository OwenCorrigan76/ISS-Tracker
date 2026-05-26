# Infrastructure

This directory contains Kubernetes manifests and scripts for deploying the ISS Kafka Tracker to Minikube.

## Directory Structure

```
infrastructure/
├── k8s/                    # Kubernetes manifests
│   ├── namespace.yaml      # Kafka namespace definition
│   ├── kafka-cluster.yaml  # Strimzi Kafka CRD
│   ├── kafka-topic.yaml    # KafkaTopic CRD for iss-positions
│   ├── *-configmap.yaml    # Service configuration (producer, consumer, frontend)
│   ├── *-deployment.yaml   # Service deployments
│   ├── *-service.yaml      # Service networking
│   └── examples/           # Example configuration overrides
└── scripts/                # Setup and deployment scripts
    ├── minikube-setup.sh   # Initialize Minikube cluster
    ├── strimzi-install.sh  # Install Strimzi operator
    ├── deploy-all.sh       # Deploy full stack
    └── cleanup.sh          # Teardown environment
```

## Quick Start

See [../specs/002-minikube-strimzi-migration/quickstart.md](../specs/002-minikube-strimzi-migration/quickstart.md) for complete setup instructions.

### TL;DR

```bash
# 1. Start Minikube cluster
./infrastructure/scripts/minikube-setup.sh

# 2. Install Strimzi operator
./infrastructure/scripts/strimzi-install.sh

# 3. Deploy application
./infrastructure/scripts/deploy-all.sh

# 4. Access frontend
minikube service iss-frontend-service
```

## Kubernetes Resources

### Namespaces

- **kafka**: Kafka cluster and Strimzi operator
- **default**: Application services (producer, consumer, frontend)

### Kafka Resources (Strimzi CRDs)

- **Kafka cluster**: `iss-kafka` (1 broker, KRaft mode, ephemeral storage)
- **KafkaTopic**: `iss-positions` (3 partitions, 7-day retention)

### Application Services

- **iss-producer**: Polls ISS API every 10 seconds, publishes to Kafka
- **iss-consumer-api**: Consumes from Kafka, WebSocket server on port 8000
- **iss-frontend**: React app served by Nginx, accessible on port 3000

## Configuration Management

Service configuration is externalized via ConfigMaps:

- `producer-config`: Kafka bootstrap servers, topic, API URL, poll interval
- `consumer-config`: Kafka bootstrap servers, topic, consumer group ID, WebSocket port
- `frontend-config`: WebSocket URL

To update configuration:

```bash
# Edit ConfigMap
vi infrastructure/k8s/producer-configmap.yaml

# Apply changes
kubectl apply -f infrastructure/k8s/producer-configmap.yaml

# Restart service
kubectl rollout restart deployment/iss-producer
```

## Resource Requirements

Minikube should be started with:

- **CPUs**: 4
- **Memory**: 8GB
- **Driver**: Docker

These resources support:

- Kafka broker: 2GB-3GB RAM
- Producer: 512MB-768MB RAM
- Consumer: 512MB-768MB RAM
- Frontend: 128MB-256MB RAM
- Strimzi operator: 256MB-384MB RAM

## Troubleshooting

See [../specs/002-minikube-strimzi-migration/quickstart.md#troubleshooting](../specs/002-minikube-strimzi-migration/quickstart.md#troubleshooting) for common issues and solutions.

### Quick Diagnostics

```bash
# Check all pods
kubectl get pods --all-namespaces

# Check Kafka cluster status
kubectl get kafka -n kafka

# Check Kafka topic
kubectl get kafkatopic -n kafka

# View service logs
kubectl logs -f deployment/iss-producer
kubectl logs -f deployment/iss-consumer-api
```

## Design Documentation

For detailed architecture and design decisions:

- [Specification](../specs/002-minikube-strimzi-migration/spec.md)
- [Implementation Plan](../specs/002-minikube-strimzi-migration/plan.md)
- [Research & Decisions](../specs/002-minikube-strimzi-migration/research.md)
- [Data Model](../specs/002-minikube-strimzi-migration/data-model.md)
- [Contracts](../specs/002-minikube-strimzi-migration/contracts/)
