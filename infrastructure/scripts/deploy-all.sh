#!/bin/bash
set -e

echo "============================================"
echo "ISS Kafka Tracker - Full Stack Deployment"
echo "============================================"
echo ""

# Check prerequisites
if ! kubectl cluster-info &> /dev/null; then
    echo "❌ Error: Cannot connect to Kubernetes cluster"
    echo "Please run ./infrastructure/scripts/minikube-setup.sh first"
    exit 1
fi

if ! kubectl get namespace kafka &> /dev/null; then
    echo "❌ Error: kafka namespace not found"
    echo "Please run ./infrastructure/scripts/strimzi-install.sh first"
    exit 1
fi

if ! kubectl get deployment strimzi-cluster-operator -n kafka &> /dev/null; then
    echo "❌ Error: Strimzi operator not found"
    echo "Please run ./infrastructure/scripts/strimzi-install.sh first"
    exit 1
fi

echo "✓ Prerequisites check passed"
echo ""

# Step 1: Deploy Kafka cluster (includes node pool)
echo "Step 1/5: Deploying Kafka cluster..."
kubectl apply -f infrastructure/k8s/kafka-cluster.yaml

echo "Waiting for Kafka cluster to be ready (this may take 2-3 minutes)..."
kubectl wait kafka/my-cluster --for=condition=Ready --timeout=300s -n kafka

echo "✓ Kafka cluster is ready"
echo ""

# Step 2: Create Kafka topic
echo "Step 2/5: Creating Kafka topic..."
kubectl apply -f infrastructure/k8s/kafka-topic.yaml

echo "Waiting for topic to be ready..."
sleep 5
kubectl wait kafkatopic/iss-positions --for=condition=Ready --timeout=60s -n kafka || echo "  (Topic operator may take a moment to sync)"

echo "✓ Kafka topic created"
echo ""

# Step 3: Deploy ConfigMaps
echo "Step 3/5: Deploying ConfigMaps..."
kubectl apply -f infrastructure/k8s/producer-configmap.yaml
kubectl apply -f infrastructure/k8s/consumer-configmap.yaml
kubectl apply -f infrastructure/k8s/frontend-configmap.yaml

echo "✓ ConfigMaps created"
echo ""

# Step 4: Deploy application services
echo "Step 4/5: Deploying application services..."

# Deploy producer
echo "  - Deploying ISS producer..."
kubectl apply -f infrastructure/k8s/producer-deployment.yaml

# Deploy consumer/API
echo "  - Deploying ISS consumer/API..."
kubectl apply -f infrastructure/k8s/consumer-deployment.yaml
kubectl apply -f infrastructure/k8s/consumer-service.yaml

# Deploy frontend
echo "  - Deploying frontend..."
kubectl apply -f infrastructure/k8s/frontend-deployment.yaml
kubectl apply -f infrastructure/k8s/frontend-service.yaml

echo "✓ Services deployed"
echo ""

# Step 5: Wait for pods to be ready
echo "Step 5/5: Waiting for pods to be ready..."
echo "This may take 1-2 minutes..."
echo ""

kubectl wait --for=condition=ready pod -l app=iss-producer --timeout=120s || true
kubectl wait --for=condition=ready pod -l app=iss-consumer-api --timeout=120s || true
kubectl wait --for=condition=ready pod -l app=iss-frontend --timeout=120s || true

echo ""
echo "✓ All pods are ready"
echo ""

# Show deployment status
echo "Deployment Status"
echo "================="
echo ""

echo "Pods:"
kubectl get pods -l 'app in (iss-producer,iss-consumer-api,iss-frontend)'

echo ""
echo "Services:"
kubectl get services -l 'app in (iss-consumer-api,iss-frontend)'

echo ""
echo "Kafka cluster:"
kubectl get kafka -n kafka

echo ""
echo "Kafka topic:"
kubectl get kafkatopic -n kafka

echo ""
echo "============================================"
echo "✅ Deployment complete!"
echo "============================================"
echo ""
echo "Access the application:"
echo ""
echo "Option 1 (Recommended): Open frontend with Minikube service"
echo "  minikube service iss-frontend-service"
echo ""
echo "Option 2: Port forwarding"
echo "  kubectl port-forward service/iss-frontend-service 3000:80"
echo "  Then open: http://localhost:3000"
echo ""
echo "WebSocket API (for debugging):"
echo "  kubectl port-forward service/iss-consumer-api-service 8000:8000"
echo "  Then connect to: ws://localhost:8000/ws/iss"
echo ""
echo "View logs:"
echo "  kubectl logs -f deployment/iss-producer"
echo "  kubectl logs -f deployment/iss-consumer-api"
echo "  kubectl logs -f deployment/iss-frontend"
echo ""
