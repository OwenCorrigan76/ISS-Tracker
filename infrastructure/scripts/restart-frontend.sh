#!/bin/bash
echo "Restarting Frontend..."
kubectl rollout restart deployment/iss-frontend
kubectl rollout status deployment/iss-frontend
echo "✓ Frontend restarted"
