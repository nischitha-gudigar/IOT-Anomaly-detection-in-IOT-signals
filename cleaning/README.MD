# Cleaning Service

This service subscribes to raw/cleaned sensor data from MQTT, cleans it, and republishes cleaned data to a specified topic.

## Docker Build & Run

### Build
```bash
docker build -t iotone-cleaning .
```

### Run (standalone)
```bash
docker run --rm \
  -e MQTT_BROKER=mosquitto \
  -e MQTT_PORT=1883 \
  -e MQTT_TOPIC=raspberrypi/cleaned \
  -v $(pwd):/app \
  --network="host" \
  iotone-cleaning
```


Or use with docker-compose (build and run):
```bash
docker compose up --build cleaning
```

## Environment Variables
- `MQTT_BROKER`: MQTT broker host (default: mosquitto)
- `MQTT_PORT`: MQTT broker port (default: 1883)
- `MQTT_TOPIC`: Topic to publish cleaned data (default: raspberrypi/cleaned)

## Output
- Cleaned data is saved to `cleaned_sensor_data.json` and published to MQTT.
- Logs are written to `mqtt_cleaned_data.log`.
