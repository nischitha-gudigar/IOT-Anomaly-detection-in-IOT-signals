# Write to InfluxDB Microservice

This module contains the microservice for subscribing to MQTT topics and writing incoming sensor data to InfluxDB.

## Contents
- `write_to_influxdb.py`: Python script to subscribe to MQTT and write data to InfluxDB.
- `requirements.txt`: Python dependencies.
- `writer.Dockerfile`: Build instructions for the writer container.

## Usage
Build and run this service as a separate container. See the main project `docker-compose.yml` for orchestration with InfluxDB and other services.

## Build and Run with Docker Compose and Multiple .env Files

To build and run the write_to_influx container using `.env.local` files, run:

```bash
docker compose --env-file .env.local up --build influxdb-writer
```

- This will use environment variables from both files (with `.env.local` taking precedence if there are duplicates).
- Make sure InfluxDB and MQTT broker are running and accessible.
