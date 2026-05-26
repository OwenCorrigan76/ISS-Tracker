# Deployment Validation Checklist

Use this checklist to verify successful deployment of the ISS Kafka Tracker on Minikube.

## Pre-Deployment Checks

- [ ] Minikube is installed (`minikube version`)
- [ ] kubectl is installed (`kubectl version --client`)
- [ ] Docker is running (`docker ps`)
- [ ] At least 8GB RAM available for Minikube
- [ ] At least 10GB free disk space

## Minikube Cluster Validation

- [ ] Cluster starts successfully (`./infrastructure/scripts/minikube-setup.sh`)
- [ ] kubectl can connect to cluster (`kubectl cluster-info`)
- [ ] Node is Ready (`kubectl get nodes` shows STATUS: Ready)
- [ ] Ingress addon enabled (`minikube addons list | grep ingress`)
- [ ] Metrics-server addon enabled (`minikube addons list | grep metrics-server`)

## Strimzi Operator Validation

- [ ] Strimzi operator installed (`./infrastructure/scripts/strimzi-install.sh`)
- [ ] kafka namespace exists (`kubectl get namespace kafka`)
- [ ] Operator pod is Running (`kubectl get pods -n kafka -l name=strimzi-cluster-operator`)
- [ ] Operator deployment is Available (`kubectl get deployment -n kafka strimzi-cluster-operator`)

## Kafka Cluster Validation

- [ ] Kafka cluster deployed (`kubectl apply -f infrastructure/k8s/kafka-cluster.yaml`)
- [ ] Kafka cluster is Ready (`kubectl get kafka -n kafka iss-kafka` shows READY: True)
- [ ] Kafka broker pod is Running (`kubectl get pods -n kafka -l strimzi.io/name=iss-kafka-kafka`)
- [ ] Topic operator pod is Running (`kubectl get pods -n kafka -l strimzi.io/name=iss-kafka-entity-operator`)
- [ ] Kafka bootstrap service exists (`kubectl get service -n kafka iss-kafka-kafka-bootstrap`)

## Kafka Topic Validation

- [ ] Topic created (`kubectl apply -f infrastructure/k8s/kafka-topic.yaml`)
- [ ] Topic is Ready (`kubectl get kafkatopic -n kafka iss-positions` shows READY: True)
- [ ] Topic has 3 partitions (`kubectl exec -n kafka iss-kafka-kafka-0 -- bin/kafka-topics.sh --bootstrap-server localhost:9092 --describe --topic iss-positions`)

## Application Deployment Validation

### ConfigMaps
- [ ] Producer ConfigMap created (`kubectl get configmap producer-config`)
- [ ] Consumer ConfigMap created (`kubectl get configmap consumer-config`)
- [ ] Frontend ConfigMap created (`kubectl get configmap frontend-config`)

### Services
- [ ] Consumer Service created (`kubectl get service iss-consumer-api-service`)
- [ ] Frontend Service created (`kubectl get service iss-frontend-service`)

### Deployments
- [ ] Producer Deployment created (`kubectl get deployment iss-producer`)
- [ ] Consumer Deployment created (`kubectl get deployment iss-consumer-api`)
- [ ] Frontend Deployment created (`kubectl get deployment iss-frontend`)

### Pods
- [ ] Producer pod is Running (`kubectl get pods -l app=iss-producer`)
- [ ] Producer pod is Ready (1/1) (`kubectl get pods -l app=iss-producer`)
- [ ] Consumer pod is Running (`kubectl get pods -l app=iss-consumer-api`)
- [ ] Consumer pod is Ready (1/1) (`kubectl get pods -l app=iss-consumer-api`)
- [ ] Frontend pod is Running (`kubectl get pods -l app=iss-frontend`)
- [ ] Frontend pod is Ready (1/1) (`kubectl get pods -l app=iss-frontend`)

## Functional Validation

### Producer
- [ ] Producer logs show ISS API polling (`kubectl logs deployment/iss-producer`)
- [ ] Producer logs show successful Kafka publishing
- [ ] No error messages in producer logs

### Consumer
- [ ] Consumer logs show Kafka connection (`kubectl logs deployment/iss-consumer-api`)
- [ ] Consumer logs show message consumption
- [ ] WebSocket server is listening on port 8000
- [ ] Readiness probe passes (`kubectl get pods -l app=iss-consumer-api` shows READY: 1/1)

### Kafka
- [ ] Messages are in topic (`kubectl exec -n kafka iss-kafka-kafka-0 -- bin/kafka-console-consumer.sh --bootstrap-server localhost:9092 --topic iss-positions --from-beginning --max-messages 5`)
- [ ] Consumer group exists (`kubectl exec -n kafka iss-kafka-kafka-0 -- bin/kafka-consumer-groups.sh --bootstrap-server localhost:9092 --list`)
- [ ] Consumer lag is healthy (`./infrastructure/scripts/check-consumer-lag.sh` shows lag < 100)

### Frontend
- [ ] Frontend Service has external IP or pending LoadBalancer (`kubectl get service iss-frontend-service`)
- [ ] Frontend is accessible (`minikube service iss-frontend-service` opens browser)
- [ ] Frontend displays ISS tracker UI
- [ ] ISS position updates every 10 seconds in browser
- [ ] Map shows ISS location moving

## Performance Validation

- [ ] All pods use reasonable resources (`kubectl top pods`)
- [ ] No pods are being OOM killed (`kubectl get events --sort-by='.lastTimestamp'`)
- [ ] Minikube cluster has available resources (`kubectl top nodes`)

## Diagnostic Script Validation

- [ ] Kafka diagnostics script runs successfully (`./infrastructure/scripts/kafka-diagnostics.sh`)
- [ ] Consumer lag script runs successfully (`./infrastructure/scripts/check-consumer-lag.sh`)
- [ ] All diagnostic outputs show healthy status

## Configuration Management Validation

- [ ] ConfigMap can be updated (`vi infrastructure/k8s/producer-configmap.yaml`)
- [ ] Changes apply successfully (`kubectl apply -f infrastructure/k8s/producer-configmap.yaml`)
- [ ] Deployment restarts with new config (`kubectl rollout restart deployment/iss-producer`)
- [ ] Service picks up new configuration (verify in logs)

## Service Resilience Validation

- [ ] Deleting producer pod auto-restarts (`kubectl delete pod <producer-pod>`)
- [ ] Deleting consumer pod auto-restarts (`kubectl delete pod <consumer-pod>`)
- [ ] Other services unaffected when one pod is deleted
- [ ] Services reconnect to Kafka after restart

## Cleanup Validation

- [ ] Cleanup script runs without errors (`./infrastructure/scripts/cleanup.sh`)
- [ ] All application resources deleted (`kubectl get all`)
- [ ] Kafka resources optionally deleted (`kubectl get kafka -n kafka`)
- [ ] Minikube cluster optionally deleted (`minikube status`)

## Documentation Validation

- [ ] quickstart.md is accurate and complete
- [ ] infrastructure/README.md is accurate
- [ ] TROUBLESHOOTING.md covers common issues
- [ ] All scripts have execute permissions and run without errors

## Sign-Off

- [ ] All validation checks passed
- [ ] End-to-end flow verified (API → Producer → Kafka → Consumer → Browser)
- [ ] Documentation is complete and accurate
- [ ] Ready for user testing

**Validated By**: _______________  
**Date**: _______________  
**Notes**: _______________
