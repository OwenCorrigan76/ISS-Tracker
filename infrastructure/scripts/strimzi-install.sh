#!/bin/bash
set -e

echo "========================================"
echo "ISS Kafka Tracker - Strimzi Installation"
echo "========================================"
echo ""

# Check if kubectl is available
if ! command -v kubectl &> /dev/null; then
    echo "❌ Error: kubectl is not installed"
    exit 1
fi

# Check if Kubernetes cluster is accessible
if ! kubectl cluster-info &> /dev/null; then
    echo "❌ Error: Cannot connect to Kubernetes cluster"
    echo "Please run ./infrastructure/scripts/minikube-setup.sh first"
    exit 1
fi

echo "✓ Kubernetes cluster is accessible"
echo ""

# Create kafka namespace
echo "Creating kafka namespace..."
kubectl apply -f infrastructure/k8s/namespace.yaml

echo "✓ Kafka namespace created"
echo ""

# Install Strimzi operator
echo "Installing Strimzi operator (version 0.50.0)..."
echo "This will install Strimzi CRDs and cluster operator..."
echo ""

kubectl create -f 'https://strimzi.io/install/latest?namespace=kafka' -n kafka || true

echo ""
echo "Waiting for Strimzi operator to be ready..."
echo "This may take 1-2 minutes..."
echo ""

# Wait for operator deployment to be ready
kubectl wait --for=condition=available --timeout=300s \
    deployment/strimzi-cluster-operator -n kafka

echo ""
echo "✓ Strimzi operator is ready"
echo ""

# Show operator status
echo "Strimzi operator pod:"
kubectl get pods -n kafka -l name=strimzi-cluster-operator

echo ""
echo "========================================"
echo "✅ Strimzi installation complete!"
echo "========================================"
echo ""
echo "Strimzi operator is running and ready to manage Kafka clusters"
echo "Next step: Deploy Kafka cluster with ./infrastructure/scripts/deploy-all.sh"
echo ""
