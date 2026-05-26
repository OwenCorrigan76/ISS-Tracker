# Kafka Topic Contract

**Feature**: 002-minikube-strimzi-migration  
**Date**: 2026-05-26  
**Purpose**: Define Kafka topic configuration and message format contract

## Topic Configuration

### Topic: `iss-positions`

**Purpose**: Stream of real-time ISS (International Space Station) position updates

**CRD Definition** (Strimzi KafkaTopic):
```yaml
apiVersion: kafka.strimzi.io/v1beta2
kind: KafkaTopic
metadata:
  name: iss-positions
  namespace: kafka
  labels:
    strimzi.io/cluster: iss-kafka
spec:
  partitions: 3
  replicas: 1
  config:
    retention.ms: 604800000      # 7 days
    segment.bytes: 1073741824    # 1GB
```

**Configuration Details**:

| Parameter | Value | Rationale |
|-----------|-------|-----------|
| **Partitions** | 3 | Enables parallel consumption (matches Docker Compose setup) |
| **Replication Factor** | 1 | Single broker in local dev (no redundancy) |
| **Retention Period** | 7 days (604800000ms) | Reasonable history for debugging, auto-cleanup prevents disk fill |
| **Segment Size** | 1GB | Default Kafka segment size, appropriate for message volume |
| **Cleanup Policy** | delete (default) | Time-based retention, not compaction (positions are temporal) |

**Estimated Volume**:
- **Message Rate**: 1 message every 10 seconds = 6 messages/minute = 360 messages/hour
- **Message Size**: ~250 bytes JSON payload
- **Daily Volume**: 360 msg/hr × 24 hr = 8,640 messages/day ≈ 2.16 MB/day
- **7-Day Retention**: ~15 MB (negligible for development environment)

---

## Message Format

### Schema Version: 1.0

**Encoding**: UTF-8 JSON (plain text)  
**Compression**: None (Kafka broker-level compression can be enabled separately)  
**Key**: Null (messages not keyed, round-robin partition assignment)

### Message Structure

```json
{
  "name": "iss",
  "id": 25544,
  "latitude": 40.7128,
  "longitude": -74.0060,
  "altitude": 408.123,
  "velocity": 27500.5,
  "timestamp": 1716700800,
  "visibility": "daylight"
}
```

### Field Definitions

| Field | Type | Required | Constraints | Description |
|-------|------|----------|-------------|-------------|
| `name` | string | Yes | Length 1-50, typically "iss" | Satellite identifier |
| `id` | integer | Yes | Positive integer, typically 25544 | NORAD catalog number |
| `latitude` | float | Yes | -90.0 to 90.0 | Degrees north (negative = south) |
| `longitude` | float | Yes | -180.0 to 180.0 | Degrees east (negative = west) |
| `altitude` | float | Yes | Positive, typically 400-420 km | Height above sea level in kilometers |
| `velocity` | float | Yes | Positive, typically 27000-28000 km/h | Ground speed |
| `timestamp` | integer | Yes | Unix epoch seconds | Event time (UTC) |
| `visibility` | string | Yes | "daylight" \| "eclipsed" | Sunlight visibility status |

### Validation Rules

**Producer Responsibilities**:
- All required fields present
- Numeric fields within valid ranges
- Timestamp is current (within last 60 seconds)
- JSON is well-formed and parseable

**Consumer Responsibilities**:
- Tolerate additional fields (forward compatibility)
- Reject messages missing required fields
- Log invalid messages, do not crash

### Data Source

**Upstream API**: https://api.wheretheiss.at/v1/satellites/25544

**Transformation**:
- API response is already in correct format
- Producer performs pass-through (no schema transformation)
- Producer may add/enrich fields in future versions (consumers must tolerate)

---

## Producer Contract

### Guarantees

**Publishing Frequency**: Target 10-second intervals (configurable via `POLL_INTERVAL_SECONDS`)

**At-Least-Once Delivery**:
- Producer uses `acks=1` (leader acknowledgment)
- Retries on transient failures (network errors, broker unavailable)
- Idempotence not enabled (duplicate messages possible on retry)

**Ordering**: No ordering guarantee across partitions (round-robin assignment)

**Error Handling**:
- API fetch failure: Log error, skip message, continue polling
- Kafka publish failure: Retry with exponential backoff (max 3 retries)
- Persistent failure: Exit pod (Kubernetes restarts)

### Message Key Strategy

**Current**: Null (no key)

**Rationale**:
- All messages equal priority
- No need for partition affinity
- Enables even distribution across partitions

**Future Enhancement**: Could key by timestamp modulo for deterministic partition assignment

---

## Consumer Contract

### Consumption Model

**Consumer Group**: `iss-consumer-group`

**Partition Assignment**:
- Single consumer instance (local dev)
- Consumes from all 3 partitions
- Cooperative rebalancing (Kafka 4.1.1 default)

**Offset Management**:
- Auto-commit every 5 seconds
- Commit on graceful shutdown
- On restart: Resume from last committed offset (at-least-once, possible duplicates)

**Delivery Semantics**: At-least-once (duplicate messages possible on consumer restart)

### Processing Guarantees

**Idempotency**: Not required (duplicate position updates are harmless in UI)

**Order**: Messages processed in offset order within each partition (cross-partition order not guaranteed)

**Backpressure**:
- Consumer processes messages synchronously
- No buffer/queue (blocking consumption if WebSocket broadcast is slow)
- If consumer lag grows, older positions discarded (real-time display, history not critical)

---

## Schema Evolution

### Backward Compatibility Rules

**Additive Changes** (Allowed):
- Adding new optional fields (consumers must ignore unknown fields)
- Example: `"altitude_unit": "km"` (clarifies altitude measurement)

**Breaking Changes** (Requires Version Bump):
- Removing required fields
- Changing field types (e.g., `timestamp` from integer to string)
- Renaming fields

### Migration Strategy (If Needed)

1. **Dual-Write Phase**: Producer writes both old and new schema to separate topics
2. **Consumer Migration**: Update consumers to read new topic, validate against new schema
3. **Cutover**: Stop writing to old topic after all consumers migrated
4. **Cleanup**: Delete old topic after retention period expires

**Current Status**: No schema changes planned, v1.0 is stable

---

## Monitoring and Observability

### Producer Metrics

**Kafka Client Metrics** (exposed via JMX or `/metrics`):
- `kafka.producer.record-send-rate`: Messages published per second
- `kafka.producer.record-error-rate`: Failed publish attempts per second
- `kafka.producer.request-latency-avg`: Average publish latency (ms)

**Custom Metrics**:
- `iss_api_fetch_success_total`: ISS API calls succeeded
- `iss_api_fetch_error_total`: ISS API calls failed
- `iss_messages_published_total`: Total messages published to Kafka

### Consumer Metrics

**Kafka Client Metrics**:
- `kafka.consumer.records-consumed-rate`: Messages consumed per second
- `kafka.consumer.records-lag`: Current consumer lag (messages behind latest offset)
- `kafka.consumer.fetch-latency-avg`: Average fetch latency (ms)

**Custom Metrics**:
- `iss_websocket_connections`: Active WebSocket connections
- `iss_messages_broadcasted_total`: Total messages sent to WebSocket clients
- `iss_consumer_errors_total`: Message processing errors

### Alerting Thresholds (Production)

- **Consumer lag > 1000 messages**: Consumer falling behind, investigate performance
- **Producer error rate > 5%**: ISS API or Kafka connectivity issues
- **No messages published for 60 seconds**: Producer pod crash or API outage

**Local Development**: No alerting, manual monitoring via logs and `kubectl` commands

---

## Topic Lifecycle

### Creation

**Method**: Declarative via Strimzi KafkaTopic CRD

**Timing**: Applied after Kafka cluster is Ready (managed by Strimzi Topic Operator)

**Validation**:
```bash
# Verify topic exists
kubectl get kafkatopic -n kafka iss-positions

# Check topic configuration
kubectl exec -n kafka iss-kafka-kafka-0 -- bin/kafka-topics.sh \
  --bootstrap-server localhost:9092 \
  --describe --topic iss-positions
```

### Updates

**Allowed**:
- Increase partition count (cannot decrease)
- Change retention period
- Change segment size

**Disallowed**:
- Decrease partition count (Kafka limitation)
- Change replication factor (requires broker scaling)

**Method**:
```bash
# Edit KafkaTopic CRD
kubectl edit kafkatopic -n kafka iss-positions

# Or apply updated YAML
kubectl apply -f infrastructure/k8s/kafka-topic.yaml
```

### Deletion

**Method**:
```bash
kubectl delete kafkatopic -n kafka iss-positions
```

**Effect**:
- Topic deleted from Kafka cluster
- All messages and metadata permanently lost
- Producers and consumers will fail until topic recreated

**Recovery**: Re-apply KafkaTopic CRD to recreate (starts empty)

---

## Contract Version History

| Version | Date | Changes | Compatibility |
|---------|------|---------|---------------|
| 1.0 | 2026-05-26 | Initial Kubernetes migration | Backward compatible with Docker Compose v1.0 |

**Compatibility Note**: Message format and topic configuration unchanged from Docker Compose deployment. Kubernetes-specific details (CRD definition, namespace) are deployment artifacts, not contract changes.
