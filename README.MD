## Docker Compose Commands for Individual Services

To start only the Mosquitto container:
```bash
docker compose --env-file .env.local up --build mosquitto
```

To start only the simulator container:
```bash
docker compose --env-file .env.local up --build simulator
```

To start only the cleaning container:
```bash
docker compose --env-file .env.local up --build cleaning
```

To start only the summarization container:
```bash
docker compose --env-file .env.local up --build summarization
```

To start only the anomaly-detector container:
```bash
docker compose --env-file .env.local up --build anomaly-detector
```

To start only the influxdb container:
```bash
docker compose --env-file .env.local up --build influxdb
```

To start only the influxdb-writer container:
```bash
docker compose --env-file .env.local up --build influxdb-writer
```

To start Mosquitto, cleaning, and summarization containers together:
```bash
docker compose --env-file .env.local up --build mosquitto cleaning summarization
```

To start all containers (full stack):
```bash
docker compose --env-file .env.local up --build
```

or, for Raspberry Pi MQTT:

```bash
docker compose --env-file .env.rpi up --build
```



# IOT Anomaly Detection System

## Overview
This application is designed to simulate, detect, and analyze anomalies in industrial sensor data using machine learning. It consists of a simulator for generating raw sensor data, an anomaly detection module using Isolation Forest, and supporting backend and messaging infrastructure.

---

## 1. Simulator: Raw Data Generation

The simulator (`simulator/simulator.py` and related scripts) mimics real-world industrial sensor data. It generates time-series data for various sensors (vibration, temperature, acoustic, etc.) across different equipment and plant sections.

### How the Simulator Works
- **Reads configuration** from `simulator/config.json` or `simulator/config/config_local_test.json` to determine plant structure, sensor types, and simulation parameters.
- **Generates sensor readings** for each sensor at regular intervals, with values sampled from realistic ranges.
- **Injects anomalies** (if configured) by altering the normal value distribution for certain sensors or time periods.
- **Outputs data** in CSV format (e.g., `simulator/sensor_data.csv`) or publishes to a message broker (e.g., MQTT via Mosquitto).

#### Example Raw Data (CSV)
| timestamp      | value | plant               | line  | department           | equipment   | sensor_id | sensor_name         | type   |
|---------------|-------|---------------------|-------|----------------------|-------------|-----------|---------------------|--------|
| 1756445152.52 | 9.57  | Cement_Plant  | Line1 | Raw Material Handling| Crusher     | 34e263d8  | vibration_sensor_1  | analog |
| ...           | ...   | ...                 | ...   | ...                  | ...         | ...       | ...                 | ...    |

---

## 2. Using Anomaly Percentage in Simulator

The simulator can be configured to inject a certain percentage of anomalies into the generated data. This is typically set in the configuration file or as a script parameter.

**Usage Example:**
```python
# In simulator.py (pseudo-code)
anomaly_percentage = 0.05  # 5% of data will be anomalous
for record in data:
		if random.random() < anomaly_percentage:
				record['value'] = inject_anomaly(record['value'])
```

This allows you to test the anomaly detection pipeline with controlled anomaly rates.

---

## 3. Raw Data Hierarchy

The raw data follows a hierarchical structure representing the plant layout:

- **Plant**
	- **Line**
		- **Department**
			- **Equipment**
				- **Sensor**

**Example:**
```
Cement_Plant
└── Line1
		└── Raw Material Handling
				└── Crusher
						├── vibration_sensor_1
						├── vibration_sensor_2
						└── temperature_sensor_1
```

Each data record includes all these fields, making it easy to filter or aggregate data at any level.

---

## 4. Anomaly Examples

**Normal Data:**
```
timestamp: 1756445152.52, value: 9.57, equipment: Crusher, sensor: vibration_sensor_1
```

**Anomalous Data:**
```
timestamp: 1756445152.52, value: 99.99, equipment: Crusher, sensor: vibration_sensor_1  # Value far outside normal range
```

Anomalies can be sudden spikes, drops, or values outside expected operational ranges.

---

## 5. How the Anomaly Detector Fetches Raw Data

The anomaly detector (`anomaly_detector/detect_anomalies.py` and related scripts):
- **Reads data** from CSV files (e.g., `sensor_data.csv`) or subscribes to MQTT topics for real-time data.
- **Preprocesses** the data (e.g., scaling, feature extraction).
- **Feeds data** into the trained Isolation Forest model for anomaly scoring.

---

## 6. Isolation Forest: Training with Example

The Isolation Forest algorithm is used to train the anomaly detection model on historical (mostly normal) sensor data.

**Training Example (Python):**
```python
from sklearn.ensemble import IsolationForest
import pandas as pd

# Load data
df = pd.read_csv('sensor_data.csv')
X = df[['value']]

# Train model
model = IsolationForest(contamination=0.05)
model.fit(X)

# Save model
import joblib
joblib.dump(model, 'all_isolation_forest_models.pkl')
```

---

## 7. Anomaly Detection: How It Works (with Example)

**Detection Example (Python):**
```python
import joblib
import pandas as pd

# Load model and new data
model = joblib.load('all_isolation_forest_models.pkl')
df = pd.read_csv('sensor_data.csv')
X = df[['value']]

# Predict anomalies
df['anomaly'] = model.predict(X)
# -1 = anomaly, 1 = normal

# Example output
print(df[df['anomaly'] == -1])  # Show detected anomalies
```

---

## 8. System Architecture

1. **Simulator** generates and (optionally) publishes sensor data.
2. **Mosquitto (MQTT Broker)** relays real-time data.
3. **Anomaly Detector** fetches data, applies the Isolation Forest model, and flags anomalies.
4. **Backend** can be used for visualization, alerting, or further processing.

---

## 9. References
- [Isolation Forest Documentation (scikit-learn)](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.IsolationForest.html)
- [MQTT Protocol](https://mqtt.org/)

---

## Influx db
http://localhost:8086
token - my-token
org - my-org
bucker raw_sensor_data


## For Postgress check
docker exec -it iotone-postgres psql -U p10user -d P10IoTSolutions
