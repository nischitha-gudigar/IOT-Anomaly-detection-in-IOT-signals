# Industrial Sensor Simulator with MQTT

Simulates industrial sensors (vibration, temperature, acoustic, position) publishing data to an MQTT broker. Designed to generate realistic hierarchical sensor data for plants, equipment, and sensors with configurable sampling rates and anomaly injection.

---

## Features

- Hierarchical plant → line → department → equipment → sensor structure
- Sensor counts scale automatically with plant capacity
- Different sampling rates per sensor type and equipment override support
- Realistic anomaly injection (spike, drift, stuck, dropout)
- MQTT publishing to topics following hierarchy
- Optional CSV logging of generated data
- Uses asyncio for concurrent sensor simulation
- Easily configurable via JSON config file

---

## Requirements

- Python 3.8+
- `paho-mqtt` Python library
- Docker (for MQTT broker container)
- Mosquitto MQTT broker (can be run via Docker)

---

## Run

 - Start using Docker Compose
  docker-compose up --build
  This command builds and starts both the MQTT broker and the sensor simulator services automatically.

 - Configuration
  If you want to disable CSV logging or change parameters such as capacity and sampling rates, update the config.json file before running.

 - MQTT Subscription Examples
    From the host machine (assuming MQTT broker is running on mosquitto):

   - Subscribe to all topics (all sensors in all plants):
      mosquitto_sub -h mosquitto -p 1883 -t "#" -v

   - Subscribe to all sensors under a specific line:
      mosquitto_sub -h mosquitto -p 1883 -t "Cement_Plant/Line1/#" -v

   - Subscribe to all sensors under a specific department or equipment similarly by adjusting the topic wildcard:
      mosquitto_sub -h mosquitto -p 1883 -t "Cement_Plant/Line1/Maintenance/#" -v

  - From inside the Mosquitto Docker container:
    docker exec -it mosquitto mosquitto_sub -h mosquitto -p 1883 -t "#" -v

