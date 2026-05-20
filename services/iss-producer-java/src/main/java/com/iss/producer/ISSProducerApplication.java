package com.iss.producer;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ObjectNode;
import okhttp3.OkHttpClient;
import okhttp3.Request;
import okhttp3.Response;
import org.apache.kafka.clients.producer.KafkaProducer;
import org.apache.kafka.clients.producer.ProducerConfig;
import org.apache.kafka.clients.producer.ProducerRecord;
import org.apache.kafka.clients.producer.RecordMetadata;
import org.apache.kafka.common.serialization.StringSerializer;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.time.Instant;
import java.util.Properties;
import java.util.concurrent.Future;

public class ISSProducerApplication {
    private static final Logger logger = LoggerFactory.getLogger(ISSProducerApplication.class);
    private static final ObjectMapper objectMapper = new ObjectMapper();

    private final String issApiUrl;
    private final String kafkaTopic;
    private final int pollIntervalSeconds;
    private final KafkaProducer<String, String> producer;
    private final OkHttpClient httpClient;
    private volatile boolean running = true;

    public ISSProducerApplication(String bootstrapServers, String topic, String apiUrl, int pollInterval) {
        this.issApiUrl = apiUrl;
        this.kafkaTopic = topic;
        this.pollIntervalSeconds = pollInterval;
        this.httpClient = new OkHttpClient();

        Properties props = new Properties();
        props.put(ProducerConfig.BOOTSTRAP_SERVERS_CONFIG, bootstrapServers);
        props.put(ProducerConfig.KEY_SERIALIZER_CLASS_CONFIG, StringSerializer.class.getName());
        props.put(ProducerConfig.VALUE_SERIALIZER_CLASS_CONFIG, StringSerializer.class.getName());
        props.put(ProducerConfig.ACKS_CONFIG, "all");
        props.put(ProducerConfig.RETRIES_CONFIG, 3);
        props.put(ProducerConfig.MAX_IN_FLIGHT_REQUESTS_PER_CONNECTION, 1);
        props.put(ProducerConfig.COMPRESSION_TYPE_CONFIG, "gzip");

        this.producer = new KafkaProducer<>(props);
        logger.info("Kafka producer initialized");
    }

    public void start() {
        logger.info("Starting ISS position producer");
        logger.info("ISS API URL: {}", issApiUrl);
        logger.info("Kafka topic: {}", kafkaTopic);
        logger.info("Poll interval: {} seconds", pollIntervalSeconds);

        Runtime.getRuntime().addShutdownHook(new Thread(this::shutdown));

        while (running) {
            try {
                fetchAndPublish();
                Thread.sleep(pollIntervalSeconds * 1000L);
            } catch (InterruptedException e) {
                logger.info("Producer interrupted, shutting down");
                break;
            } catch (Exception e) {
                logger.error("Error in producer loop", e);
                try {
                    Thread.sleep(5000);
                } catch (InterruptedException ie) {
                    break;
                }
            }
        }

        shutdown();
    }

    private void fetchAndPublish() {
        try {
            String positionData = fetchISSPosition();
            if (positionData != null) {
                publishToKafka(positionData);
            }
        } catch (Exception e) {
            logger.error("Failed to fetch and publish ISS position", e);
        }
    }

    private String fetchISSPosition() {
        Request request = new Request.Builder()
            .url(issApiUrl)
            .build();

        try (Response response = httpClient.newCall(request).execute()) {
            if (!response.isSuccessful()) {
                logger.error("ISS API request failed: {}", response.code());
                return null;
            }

            String body = response.body().string();
            JsonNode apiData = objectMapper.readTree(body);

            ObjectNode position = objectMapper.createObjectNode()
                .put("satellite_id", apiData.get("id").asInt())
                .put("name", apiData.get("name").asText())
                .put("latitude", apiData.get("latitude").asDouble())
                .put("longitude", apiData.get("longitude").asDouble())
                .put("altitude", apiData.get("altitude").asDouble())
                .put("velocity", apiData.get("velocity").asDouble())
                .put("visibility", apiData.get("visibility").asText())
                .put("timestamp", apiData.get("timestamp").asLong());

            ObjectNode kafkaMessage = objectMapper.createObjectNode()
                .put("event_type", "position_update")
                .put("timestamp", Instant.now().toString())
                .put("satellite_id", apiData.get("id").asInt());
            kafkaMessage.set("position", position);

            logger.debug("Fetched ISS position: lat={}, lon={}",
                apiData.get("latitude").asDouble(),
                apiData.get("longitude").asDouble());

            return objectMapper.writeValueAsString(kafkaMessage);
        } catch (Exception e) {
            logger.error("Failed to fetch ISS position from API", e);
            return null;
        }
    }

    private void publishToKafka(String message) {
        try {
            JsonNode messageNode = objectMapper.readTree(message);
            String key = String.valueOf(messageNode.get("satellite_id").asInt());

            ProducerRecord<String, String> record = new ProducerRecord<>(kafkaTopic, key, message);

            Future<RecordMetadata> future = producer.send(record, (metadata, exception) -> {
                if (exception != null) {
                    logger.error("Failed to publish message", exception);
                } else {
                    logger.info("Published to topic={} partition={} offset={}",
                        metadata.topic(), metadata.partition(), metadata.offset());
                }
            });

        } catch (Exception e) {
            logger.error("Failed to publish to Kafka", e);
        }
    }

    private void shutdown() {
        logger.info("Shutting down producer");
        running = false;
        if (producer != null) {
            producer.flush();
            producer.close();
        }
    }

    public static void main(String[] args) {
        String bootstrapServers = System.getenv().getOrDefault("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092");
        String topic = System.getenv().getOrDefault("KAFKA_TOPIC", "iss-positions");
        String apiUrl = System.getenv().getOrDefault("ISS_API_URL", "https://api.wheretheiss.at/v1/satellites/25544");
        int pollInterval = Integer.parseInt(System.getenv().getOrDefault("POLL_INTERVAL_SECONDS", "10"));

        ISSProducerApplication app = new ISSProducerApplication(bootstrapServers, topic, apiUrl, pollInterval);
        app.start();
    }
}
