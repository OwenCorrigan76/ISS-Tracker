#!/bin/bash

echo "==========================================="
echo "ISS Kafka Tracker - Kafka Diagnostics"
echo "==========================================="
echo ""

# Check if kubectl is available
if ! kubectl cluster-info &> /dev/null; then
    echo "❌ Error: Cannot connect to Kubernetes cluster"
    exit 1
fi

# Step 1: Check Kafka cluster status
echo "1. Kafka Cluster Status"
echo "------------------------"
kubectl get kafka -n kafka iss-kafka

KAFKA_READY=$(kubectl get kafka -n kafka iss-kafka -o jsonpath='{.status.conditions[?(@.type=="Ready")].status}')
if [ "$KAFKA_READY" = "True" ]; then
    echo "✓ Kafka cluster is Ready"
else
    echo "⚠️  Kafka cluster is not Ready"
    echo "Check operator logs: kubectl logs -n kafka deployment/strimzi-cluster-operator"
fi
echo ""

# Step 2: List all topics
echo "2. Kafka Topics"
echo "---------------"
kubectl get kafkatopic -n kafka

echo ""
TOPIC_READY=$(kubectl get kafkatopic -n kafka iss-positions -o jsonpath='{.status.conditions[?(@.type=="Ready")].status}' 2>/dev/null)
if [ "$TOPIC_READY" = "True" ]; then
    echo "✓ iss-positions topic is Ready"
else
    echo "⚠️  iss-positions topic is not Ready or does not exist"
fi
echo ""

# Step 3: Describe iss-positions topic
echo "3. Topic Details (iss-positions)"
echo "---------------------------------"
kubectl exec -n kafka iss-kafka-kafka-0 -- bin/kafka-topics.sh \
    --bootstrap-server localhost:9092 \
    --describe --topic iss-positions 2>/dev/null || echo "❌ Cannot describe topic"
echo ""

# Step 4: Check Kafka broker pod
echo "4. Kafka Broker Pod"
echo "-------------------"
kubectl get pods -n kafka -l strimzi.io/name=iss-kafka-kafka
echo ""

# Step 5: Check broker resource usage
echo "5. Broker Resource Usage"
echo "------------------------"
kubectl top pod -n kafka -l strimzi.io/name=iss-kafka-kafka 2>/dev/null || echo "⚠️  Metrics server not enabled"
echo ""

# Step 6: Show recent broker logs
echo "6. Recent Broker Logs (last 20 lines)"
echo "--------------------------------------"
kubectl logs -n kafka iss-kafka-kafka-0 --tail=20 2>/dev/null || echo "❌ Cannot fetch logs"
echo ""

echo "==========================================="
echo "Diagnostics complete"
echo "==========================================="
echo ""
echo "For consumer group lag, run: ./infrastructure/scripts/check-consumer-lag.sh"
echo "For full logs: kubectl logs -n kafka iss-kafka-kafka-0"
echo ""
