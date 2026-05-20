package com.iss.consumer;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.node.ObjectNode;
import org.apache.kafka.clients.consumer.ConsumerConfig;
import org.apache.kafka.clients.consumer.ConsumerRecord;
import org.apache.kafka.clients.consumer.ConsumerRecords;
import org.apache.kafka.clients.consumer.KafkaConsumer;
import org.apache.kafka.common.TopicPartition;
import org.apache.kafka.common.serialization.StringDeserializer;
import org.eclipse.jetty.server.Server;
import org.eclipse.jetty.servlet.ServletContextHandler;
import org.eclipse.jetty.servlet.ServletHolder;
import org.eclipse.jetty.websocket.server.config.JettyWebSocketServletContainerInitializer;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.time.Duration;
import java.util.Collections;
import java.util.Properties;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public class ISSConsumerApplication {
    private static final Logger logger = LoggerFactory.getLogger(ISSConsumerApplication.class);
    private static final ObjectMapper objectMapper = new ObjectMapper();

    private final String kafkaTopic;
    private final KafkaConsumer<String, String> consumer;
    private final Server webServer;
    private final WebSocketBroadcaster broadcaster;
    private final ExecutorService executor;
    private volatile boolean running = true;

    public ISSConsumerApplication(String bootstrapServers, String topic, String groupId, int wsPort) {
        this.kafkaTopic = topic;
        this.broadcaster = new WebSocketBroadcaster();
        this.executor = Executors.newSingleThreadExecutor();

        Properties props = new Properties();
        props.put(ConsumerConfig.BOOTSTRAP_SERVERS_CONFIG, bootstrapServers);
        props.put(ConsumerConfig.GROUP_ID_CONFIG, groupId);
        props.put(ConsumerConfig.KEY_DESERIALIZER_CLASS_CONFIG, StringDeserializer.class.getName());
        props.put(ConsumerConfig.VALUE_DESERIALIZER_CLASS_CONFIG, StringDeserializer.class.getName());
        props.put(ConsumerConfig.AUTO_OFFSET_RESET_CONFIG, "latest");
        props.put(ConsumerConfig.ENABLE_AUTO_COMMIT_CONFIG, "true");
        props.put(ConsumerConfig.AUTO_COMMIT_INTERVAL_MS_CONFIG, "5000");
        props.put(ConsumerConfig.SESSION_TIMEOUT_MS_CONFIG, "10000");
        props.put(ConsumerConfig.HEARTBEAT_INTERVAL_MS_CONFIG, "3000");

        this.consumer = new KafkaConsumer<>(props);
        logger.info("Kafka consumer initialized");

        this.webServer = new Server(wsPort);
        setupWebSocketServer();
        logger.info("WebSocket server configured on port {}", wsPort);
    }

    private void setupWebSocketServer() {
        ServletContextHandler context = new ServletContextHandler(ServletContextHandler.SESSIONS);
        context.setContextPath("/");
        webServer.setHandler(context);

        JettyWebSocketServletContainerInitializer.configure(context, (servletContext, wsContainer) -> {
            wsContainer.addMapping("/ws/iss", (req, resp) -> new ISSWebSocketHandler(broadcaster));
        });

        context.addServlet(new ServletHolder(new HealthCheckServlet()), "/health");
    }

    public void start() {
        logger.info("Starting ISS Consumer/API Service");
        logger.info("Kafka topic: {}", kafkaTopic);

        try {
            webServer.start();
            logger.info("WebSocket server started");
        } catch (Exception e) {
            logger.error("Failed to start WebSocket server", e);
            throw new RuntimeException(e);
        }

        Runtime.getRuntime().addShutdownHook(new Thread(this::shutdown));

        // Use manual partition assignment instead of consumer groups
        TopicPartition partition = new TopicPartition(kafkaTopic, 0);
        consumer.assign(Collections.singletonList(partition));
        consumer.seekToEnd(Collections.singletonList(partition));
        logger.info("Assigned to partition 0 of topic: {}", kafkaTopic);

        executor.submit(this::consumeLoop);

        try {
            webServer.join();
        } catch (InterruptedException e) {
            logger.info("Server interrupted");
        }
    }

    private void consumeLoop() {
        logger.info("Starting Kafka consumption loop");
        try {
            while (running) {
                ConsumerRecords<String, String> records = consumer.poll(Duration.ofMillis(1000));

                if (records.count() > 0) {
                    logger.info("Polled {} records", records.count());
                }

                for (ConsumerRecord<String, String> record : records) {
                    logger.info("Consumed message from partition {} offset {}",
                        record.partition(), record.offset());

                    // Transform Kafka message to frontend format
                    String frontendMessage = transformMessage(record.value());
                    broadcaster.broadcast(frontendMessage);
                }
            }
        } catch (Exception e) {
            if (running) {
                logger.error("Error in consumption loop", e);
            }
        } finally {
            consumer.close();
            logger.info("Kafka consumer closed");
        }
    }

    private String transformMessage(String kafkaMessage) {
        try {
            JsonNode kafkaData = objectMapper.readTree(kafkaMessage);

            // Extract position data
            JsonNode position = kafkaData.get("position");

            // Create frontend message format: { "type": "position_update", "data": { ... } }
            ObjectNode frontendMessage = objectMapper.createObjectNode();
            frontendMessage.put("type", "position_update");

            // Map Kafka position fields to frontend expected format
            ObjectNode data = objectMapper.createObjectNode();
            data.put("timestamp", kafkaData.get("timestamp").asText());
            data.put("satellite_id", position.get("satellite_id").asInt());
            data.put("latitude", position.get("latitude").asDouble());
            data.put("longitude", position.get("longitude").asDouble());
            data.put("altitude_km", position.get("altitude").asDouble());
            data.put("velocity_kmh", position.get("velocity").asDouble());
            if (position.has("visibility")) {
                data.put("visibility", position.get("visibility").asText());
            }

            frontendMessage.set("data", data);

            return objectMapper.writeValueAsString(frontendMessage);
        } catch (Exception e) {
            logger.error("Failed to transform message", e);
            return kafkaMessage; // Fallback to original
        }
    }

    private void shutdown() {
        logger.info("Shutting down consumer");
        running = false;
        executor.shutdownNow();

        try {
            webServer.stop();
            logger.info("WebSocket server stopped");
        } catch (Exception e) {
            logger.error("Error stopping web server", e);
        }

        if (consumer != null) {
            consumer.close();
        }
    }

    public static void main(String[] args) {
        String bootstrapServers = System.getenv().getOrDefault("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092");
        String topic = System.getenv().getOrDefault("KAFKA_TOPIC", "iss-positions");
        String groupId = System.getenv().getOrDefault("KAFKA_GROUP_ID", "iss-consumer-group");
        int wsPort = Integer.parseInt(System.getenv().getOrDefault("WEBSOCKET_PORT", "8000"));

        ISSConsumerApplication app = new ISSConsumerApplication(bootstrapServers, topic, groupId, wsPort);
        app.start();
    }
}
