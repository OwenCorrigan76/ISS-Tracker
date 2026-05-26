# Configuration Examples

This directory contains example ConfigMap overrides for different use cases.

## Usage

To apply an example configuration:

```bash
# Apply the example ConfigMap
kubectl apply -f infrastructure/k8s/examples/<example-file>.yaml

# Restart the affected deployment to pick up changes
kubectl rollout restart deployment/<service-name>

# Verify the configuration was applied
kubectl get configmap <configmap-name> -o yaml
```

## Available Examples

### producer-config-debug.yaml

Enhanced logging for troubleshooting producer issues.

- **LOG_LEVEL**: DEBUG
- **Use case**: Debugging ISS API connectivity, Kafka publishing issues, or message format problems

```bash
kubectl apply -f infrastructure/k8s/examples/producer-config-debug.yaml
kubectl rollout restart deployment/iss-producer
kubectl logs -f deployment/iss-producer
```

### producer-config-fast-poll.yaml

Faster ISS position updates (5-second polling interval).

- **POLL_INTERVAL_SECONDS**: 5
- **Use case**: Demo scenarios, testing high-frequency updates
- **Warning**: May hit ISS API rate limits if used continuously

```bash
kubectl apply -f infrastructure/k8s/examples/producer-config-fast-poll.yaml
kubectl rollout restart deployment/iss-producer
```

## Creating Custom Configurations

To create your own configuration override:

1. Copy the base ConfigMap from `infrastructure/k8s/<service>-configmap.yaml`
2. Modify the values in the `data` section
3. Save with a descriptive name in this directory
4. Apply and restart the deployment

## Reverting to Default

To revert to the default configuration:

```bash
kubectl apply -f infrastructure/k8s/<service>-configmap.yaml
kubectl rollout restart deployment/<service-name>
```
