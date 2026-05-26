#!/bin/bash

echo "==========================================="
echo "ISS Kafka Tracker - Cleanup"
echo "==========================================="
echo ""

# Function to confirm action
confirm() {
    read -p "$1 (y/N): " -n 1 -r
    echo
    [[ $REPLY =~ ^[Yy]$ ]]
}

# Step 1: Delete application resources
echo "Step 1: Deleting application resources..."
kubectl delete -f infrastructure/k8s/frontend-service.yaml --ignore-not-found=true
kubectl delete -f infrastructure/k8s/frontend-deployment.yaml --ignore-not-found=true
kubectl delete -f infrastructure/k8s/consumer-service.yaml --ignore-not-found=true
kubectl delete -f infrastructure/k8s/consumer-deployment.yaml --ignore-not-found=true
kubectl delete -f infrastructure/k8s/producer-deployment.yaml --ignore-not-found=true
kubectl delete -f infrastructure/k8s/frontend-configmap.yaml --ignore-not-found=true
kubectl delete -f infrastructure/k8s/consumer-configmap.yaml --ignore-not-found=true
kubectl delete -f infrastructure/k8s/producer-configmap.yaml --ignore-not-found=true

echo "✓ Application resources deleted"
echo ""

# Step 2: Delete Kafka resources (optional)
if confirm "Delete Kafka cluster? (This will delete all messages)"; then
    echo "Deleting Kafka topic..."
    kubectl delete -f infrastructure/k8s/kafka-topic.yaml --ignore-not-found=true
    
    echo "Deleting Kafka cluster..."
    kubectl delete -f infrastructure/k8s/kafka-cluster.yaml --ignore-not-found=true
    
    echo "Waiting for Kafka resources to be deleted..."
    sleep 10
    
    echo "✓ Kafka cluster deleted"
else
    echo "Skipping Kafka cluster deletion"
fi
echo ""

# Step 3: Delete Strimzi operator (optional)
if confirm "Delete Strimzi operator?"; then
    echo "Deleting Strimzi operator..."
    kubectl delete -f 'https://strimzi.io/install/latest?namespace=kafka' -n kafka --ignore-not-found=true
    kubectl delete namespace kafka --ignore-not-found=true
    
    echo "✓ Strimzi operator deleted"
else
    echo "Skipping Strimzi operator deletion"
fi
echo ""

# Step 4: Delete Minikube cluster (optional)
if confirm "Delete Minikube cluster? (This will delete the entire local Kubernetes cluster)"; then
    echo "Deleting Minikube cluster..."
    minikube delete
    
    echo "✓ Minikube cluster deleted"
else
    echo "Skipping Minikube cluster deletion"
fi

echo ""
echo "==========================================="
echo "Cleanup complete"
echo "==========================================="
echo ""
