#!/bin/bash
set -e

echo "====================================="
echo "ISS Kafka Tracker - Minikube Setup"
echo "====================================="
echo ""

# Check if minikube is installed
if ! command -v minikube &> /dev/null; then
    echo "❌ Error: minikube is not installed"
    echo "Please install minikube: https://minikube.sigs.k8s.io/docs/start/"
    exit 1
fi

# Check if kubectl is installed
if ! command -v kubectl &> /dev/null; then
    echo "❌ Error: kubectl is not installed"
    echo "Please install kubectl: https://kubernetes.io/docs/tasks/tools/"
    exit 1
fi

# Check if Docker is running
if ! docker info &> /dev/null; then
    echo "❌ Error: Docker is not running"
    echo "Please start Docker Desktop or Docker daemon"
    exit 1
fi

echo "✓ Prerequisites check passed"
echo ""

# Check if minikube is already running
if minikube status &> /dev/null; then
    echo "⚠️  Minikube cluster is already running"
    echo ""
    minikube status
    echo ""
    read -p "Do you want to delete and recreate the cluster? (y/N): " -n 1 -r
    echo ""
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        echo "Deleting existing cluster..."
        minikube delete
    else
        echo "Using existing cluster"
        exit 0
    fi
fi

echo "Starting Minikube cluster..."
echo "Configuration: 4 CPUs, 8GB RAM, Docker driver"
echo ""

minikube start \
    --cpus=4 \
    --memory=8192 \
    --driver=docker \
    --kubernetes-version=v1.28.0

echo ""
echo "✓ Minikube cluster started successfully"
echo ""

# Enable required addons
echo "Enabling Minikube addons..."
minikube addons enable ingress
minikube addons enable metrics-server

echo ""
echo "✓ Addons enabled"
echo ""

# Verify cluster is ready
echo "Verifying cluster status..."
kubectl cluster-info
echo ""

kubectl get nodes
echo ""

echo "====================================="
echo "✅ Minikube setup complete!"
echo "====================================="
echo ""
echo "Cluster is ready for Strimzi installation"
echo "Next step: ./infrastructure/scripts/strimzi-install.sh"
echo ""
