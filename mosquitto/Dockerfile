#FROM eclipse-mosquitto:2.0.21

FROM eclipse-mosquitto:latest
RUN apk update && apk add --no-cache netcat-openbsd

# Install mosquitto-clients and bash for the health check
RUN apk add --no-cache mosquitto-clients bash

# Copy custom config and healthcheck script
COPY config/mosquitto.conf /mosquitto/config/mosquitto.conf
COPY config/healthcheck.sh /mosquitto/config/healthcheck.sh

# Ensure script is executable
RUN chmod +x /mosquitto/config/healthcheck.sh

# Set healthcheck
HEALTHCHECK --interval=10s --timeout=5s --retries=3 CMD /mosquitto/config/healthcheck.sh

