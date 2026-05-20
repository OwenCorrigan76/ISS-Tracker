# Multi-stage build for ISS Consumer/API service (Java)

# Build stage
FROM maven:3.9-eclipse-temurin-17 AS builder

WORKDIR /app

# Copy pom.xml and download dependencies (cached layer)
COPY pom.xml .
RUN mvn dependency:go-offline

# Copy source code and build
COPY src ./src
RUN mvn package -DskipTests

# Runtime stage
FROM eclipse-temurin:17-jre

WORKDIR /app

# Copy the fat JAR from builder
COPY --from=builder /app/target/iss-consumer-api-1.0.0.jar app.jar

# Set environment variables
ENV KAFKA_BOOTSTRAP_SERVERS=kafka:9092
ENV KAFKA_TOPIC=iss-positions
ENV KAFKA_GROUP_ID=iss-consumer-group
ENV WEBSOCKET_PORT=8000

# Expose WebSocket port
EXPOSE 8000

# Run the application
CMD ["java", "-jar", "app.jar"]
