#!/bin/bash
echo "Restarting ISS Consumer/API..."
kubectl rollout restart deployment/iss-consumer-api
kubectl rollout status deployment/iss-consumer-api
echo "✓ Consumer/API restarted"
