#!/bin/bash
echo "Restarting ISS Producer..."
kubectl rollout restart deployment/iss-producer
kubectl rollout status deployment/iss-producer
echo "✓ Producer restarted"
