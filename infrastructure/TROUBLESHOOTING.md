# Troubleshooting Guide

This guide provides systematic approaches to diagnosing and resolving common issues with the ISS Kafka Tracker on Minikube.

## Quick Diagnostics

```bash
# Run automated diagnostics
./infrastructure/scripts/kafka-diagnostics.sh

# Check consumer lag
./infrastructure/scripts/check-consumer-lag.sh

# View all resources
kubectl get all --all-namespaces
```

---

## Symptom-Based Troubleshooting

### Pods Stuck in Pending State

**Symptom**: `kubectl get pods` shows pods in Pending status for more than 2 minutes

**Diagnosis**:
```bash
kubectl describe pod <pod-name>
```

Look for events indicating:
- "Insufficient memory" → Minikube needs more resources
- "Insufficient CPU" → Minikube needs more CPU
- "ImagePullBackOff" → Image not available

**Solutions**:

1. **Increase Minikube resources**:
   ```bash
   minikube delete
   minikube start --cpus=4 --memory=12288  # 12GB instead of 8GB
   ```

2. **Build images in Minikube**:
   ```bash
   eval $(minikube docker-env)
   cd services/iss-producer-java && docker build -t iss-producer:latest .
   cd ../iss-consumer-api-java && docker build -t iss-consumer-api:latest .
   cd ../../frontend && docker build -t iss-frontend:latest .
   ```

---

### Kafka Cluster Not Ready

**Symptom**: `kubectl get kafka -n kafka` shows READY: False

**Diagnosis**:
```bash
# Check operator logs
kubectl logs -n kafka deployment/strimzi-cluster-operator --tail=50

# Check Kafka pod status
kubectl get pods -n kafka -l strimzi.io/name=iss-kafka-kafka

# Describe Kafka resource
kubectl describe kafka -n kafka iss-kafka
```

**Common Causes & Solutions**:

1. **Operator not running**:
   ```bash
   kubectl get pods -n kafka -l name=strimzi-cluster-operator
   # If not Running, reinstall:
   ./infrastructure/scripts/strimzi-install.sh
   ```

2. **Resource limits too low**:
   ```bash
   # Check Kafka pod events
   kubectl describe pod -n kafka iss-kafka-kafka-0
   # If OOM errors, increase Kafka memory in kafka-cluster.yaml
   ```

3. **Wait longer** (Kafka takes 2-3 minutes to start):
   ```bash
   kubectl wait kafka/iss-kafka --for=condition=Ready --timeout=300s -n kafka
   ```

---

### Producer Not Publishing Messages

**Symptom**: Producer logs show no ISS API polling or Kafka errors

**Diagnosis**:
```bash
kubectl logs -f deployment/iss-producer
```

Look for:
- "NoBrokersAvailable" → Kafka not ready
- "UnknownHostException" → DNS issue
- HTTP 429 → ISS API rate limit
- HTTP 5xx → ISS API down

**Solutions**:

1. **Kafka not ready**:
   ```bash
   kubectl get kafka -n kafka iss-kafka
   # Wait for Ready: True
   kubectl wait kafka/iss-kafka --for=condition=Ready --timeout=300s -n kafka
   kubectl rollout restart deployment/iss-producer
   ```

2. **DNS resolution failure**:
   ```bash
   kubectl exec deployment/iss-producer -- nslookup iss-kafka-kafka-bootstrap.kafka.svc.cluster.local
   # Should resolve to cluster IP
   ```

3. **ISS API issues**:
   ```bash
   # Test API directly
   curl https://api.wheretheiss.at/v1/satellites/25544
   # If rate limited, increase POLL_INTERVAL_SECONDS
   ```

---

### Consumer Not Processing Messages

**Symptom**: Consumer logs show "Waiting for Kafka" or no message consumption

**Diagnosis**:
```bash
kubectl logs -f deployment/iss-consumer-api

# Check topic exists
kubectl get kafkatopic -n kafka iss-positions

# Check consumer group
./infrastructure/scripts/check-consumer-lag.sh
```

**Solutions**:

1. **Topic not created**:
   ```bash
   kubectl apply -f infrastructure/k8s/kafka-topic.yaml
   kubectl rollout restart deployment/iss-consumer-api
   ```

2. **Consumer not ready**:
   ```bash
   kubectl get pods -l app=iss-consumer-api
   # Check readiness probe
   kubectl describe pod <consumer-pod-name>
   ```

3. **Messages not in topic**:
   ```bash
   # Manually consume messages
   kubectl exec -n kafka iss-kafka-kafka-0 -- bin/kafka-console-consumer.sh \
     --bootstrap-server localhost:9092 \
     --topic iss-positions \
     --from-beginning \
     --max-messages 5
   ```

---

### Frontend Can't Connect to WebSocket

**Symptom**: Browser console shows "WebSocket connection failed"

**Diagnosis**:
```bash
# Check consumer API is running
kubectl get pods -l app=iss-consumer-api

# Check service exists
kubectl get service iss-consumer-api-service

# Test WebSocket endpoint
wscat -c ws://localhost:8000/ws/iss
```

**Solutions**:

1. **Port-forward not active**:
   ```bash
   kubectl port-forward service/iss-consumer-api-service 8000:8000
   ```

2. **Consumer not ready**:
   ```bash
   kubectl logs -f deployment/iss-consumer-api
   # Wait for "WebSocket server listening on :8000"
   ```

3. **Wrong WebSocket URL**:
   ```bash
   # Check frontend config
   kubectl get configmap frontend-config -o yaml
   # Should be ws://localhost:8000/ws/iss
   ```

---

### High Consumer Lag

**Symptom**: `./infrastructure/scripts/check-consumer-lag.sh` shows lag > 1000 messages

**Diagnosis**:
```bash
# Check consumer pod status
kubectl get pods -l app=iss-consumer-api

# Check consumer logs
kubectl logs -f deployment/iss-consumer-api

# Check resource usage
kubectl top pod -l app=iss-consumer-api
```

**Solutions**:

1. **Consumer crashed/restarting**:
   ```bash
   kubectl describe pod <consumer-pod-name>
   # Check for OOM kills, crashes
   ```

2. **Slow message processing**:
   ```bash
   # Check WebSocket connections
   kubectl logs deployment/iss-consumer-api | grep "WebSocket"
   # High connection count may slow processing
   ```

3. **Restart consumer**:
   ```bash
   kubectl rollout restart deployment/iss-consumer-api
   ```

---

### Minikube Won't Start

**Symptom**: `minikube start` fails with errors

**Diagnosis**:
```bash
minikube logs
```

**Solutions**:

1. **Docker not running**:
   ```bash
   docker ps  # Should not error
   # Start Docker Desktop
   ```

2. **Port conflicts**:
   ```bash
   # Delete and recreate
   minikube delete
   minikube start --cpus=4 --memory=8192 --driver=docker
   ```

3. **Try different driver**:
   ```bash
   # macOS
   minikube start --driver=hyperkit
   # Linux
   minikube start --driver=kvm2
   ```

---

## Resource Issues

### Out of Memory

**Symptom**: Pods killed with OOMKilled status

**Solutions**:

1. **Increase Minikube memory**:
   ```bash
   minikube delete
   minikube start --cpus=4 --memory=12288
   ```

2. **Reduce Kafka memory**:
   ```bash
   # Edit kafka-cluster.yaml
   # Set jvmOptions: "-Xmx": "1024m", "-Xms": "1024m"
   kubectl apply -f infrastructure/k8s/kafka-cluster.yaml
   ```

### Out of Disk Space

**Symptom**: "no space left on device" errors

**Solutions**:

```bash
# Clean up unused images
docker system prune -a

# Clean up Minikube
minikube ssh
docker system prune -a
exit
```

---

## Complete Reset

If all else fails, perform a complete reset:

```bash
# Delete everything
./infrastructure/scripts/cleanup.sh

# Delete Minikube cluster
minikube delete

# Start fresh
./infrastructure/scripts/minikube-setup.sh
./infrastructure/scripts/strimzi-install.sh
./infrastructure/scripts/deploy-all.sh
```

---

## Getting Help

If issues persist:

1. **Check logs**: Every component (Kafka, producer, consumer, frontend)
2. **Describe resources**: `kubectl describe` shows detailed events
3. **Resource usage**: `kubectl top` shows current utilization
4. **Consult quickstart**: [../specs/002-minikube-strimzi-migration/quickstart.md](../specs/002-minikube-strimzi-migration/quickstart.md)
5. **Review contracts**: [../specs/002-minikube-strimzi-migration/contracts/](../specs/002-minikube-strimzi-migration/contracts/)
