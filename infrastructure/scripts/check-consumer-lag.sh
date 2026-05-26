#!/bin/bash

echo "==========================================="
echo "ISS Kafka Tracker - Consumer Lag Check"
echo "==========================================="
echo ""

# Check if kubectl is available
if ! kubectl cluster-info &> /dev/null; then
    echo "❌ Error: Cannot connect to Kubernetes cluster"
    exit 1
fi

# Check consumer group lag
echo "Consumer Group: iss-consumer-group"
echo "Topic: iss-positions"
echo "-----------------------------------"
echo ""

kubectl exec -n kafka iss-kafka-kafka-0 -- bin/kafka-consumer-groups.sh \
    --bootstrap-server localhost:9092 \
    --describe --group iss-consumer-group 2>/dev/null

if [ $? -ne 0 ]; then
    echo "❌ Cannot fetch consumer group info"
    echo "Possible reasons:"
    echo "  - Kafka broker not ready"
    echo "  - Consumer group does not exist (consumer not started)"
    echo "  - Network connectivity issues"
    exit 1
fi

echo ""

# Extract lag values and alert if high
LAG=$(kubectl exec -n kafka iss-kafka-kafka-0 -- bin/kafka-consumer-groups.sh \
    --bootstrap-server localhost:9092 \
    --describe --group iss-consumer-group 2>/dev/null | awk 'NR>1 {sum+=$5} END {print sum}')

if [ ! -z "$LAG" ] && [ "$LAG" -gt 1000 ]; then
    echo "⚠️  WARNING: High consumer lag detected ($LAG messages)"
    echo ""
    echo "Possible causes:"
    echo "  - Consumer pod is down or restarting"
    echo "  - Consumer is processing messages slowly"
    echo "  - Producer is publishing faster than consumer can process"
    echo ""
    echo "Recommended actions:"
    echo "  1. Check consumer pod status: kubectl get pods -l app=iss-consumer-api"
    echo "  2. Check consumer logs: kubectl logs -f deployment/iss-consumer-api"
    echo "  3. Restart consumer if needed: kubectl rollout restart deployment/iss-consumer-api"
elif [ ! -z "$LAG" ] && [ "$LAG" -gt 100 ]; then
    echo "ℹ️  Moderate consumer lag: $LAG messages"
    echo "   This is acceptable for normal operation"
elif [ ! -z "$LAG" ]; then
    echo "✓ Consumer lag is healthy: $LAG messages"
else
    echo "ℹ️  No lag data available (consumer may not be consuming yet)"
fi

echo ""
echo "==========================================="
echo "Lag check complete"
echo "==========================================="
echo ""
