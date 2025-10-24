# Summarization Service

This service subscribes to cleaned sensor data from MQTT, summarizes it, saves the summary, and republishes the summary to a specified topic.

## Docker Build & Run

### Build
```bash
docker build -t iotone-summarization .
```

### Run (standalone)
```bash
docker run --rm \
  -e MQTT_BROKER=mosquitto \
  -e MQTT_PORT=1883 \
  -e MQTT_TOPIC=raspberrypi/cleaned \
  -v $(pwd):/app \
  --network="host" \
  iotone-summarization
```


Or use with docker-compose (build and run):
```bash
docker compose up --build summarization
```


## Environment Variables
- `MQTT_BROKER`: MQTT broker host (default: mosquitto)
- `MQTT_PORT`: MQTT broker port (default: 1883)
- `MQTT_TOPIC`: Topic to subscribe for cleaned data (default: raspberrypi/cleaned)

You can use different `.env` files for different environments:

- `.env.rpi` for Raspberry Pi MQTT:
  ```
  MQTT_BROKER=raspberrypi.local
  MQTT_PORT=1883
  MQTT_TOPIC=raspberrypi/cleaned
  ```
- `.env.local` for local MQTT:
  ```
  MQTT_BROKER=localhost
  MQTT_PORT=1883
  MQTT_TOPIC=raspberrypi/cleaned
  ```

### Run with a specific environment file

For Raspberry Pi MQTT:
```bash
docker compose --env-file .env.rpi up --build summarization
```

For local MQTT:
```bash
docker compose --env-file .env.local up --build summarization
```

## Output
- Summarized data is saved to `summarized_data.json` and published to MQTT topic `rasberrypi/summarized`.
- Logs are written to `mqtt_summarization.log`.
