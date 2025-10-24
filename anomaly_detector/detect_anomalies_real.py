import json
import time
import joblib
import pandas as pd
import psycopg2
from paho.mqtt.client import Client, MQTTv311
from datetime import datetime, timezone

# MQTT config
MQTT_BROKER = "mosquitto"   # your broker container name or IP
MQTT_PORT = 1883
MQTT_TOPIC_SENSOR = "Cement_Plant/#"
MQTT_TOPIC_ANOMALY = "raspberrypi/anomalies"

# Postgres config
PG_HOST = "postgres"    # your postgres container name
PG_PORT = 5432
PG_DB = "P10IoTSolutions"
PG_USER = "p10user"
PG_PASS = "p10user"

# Load models once
MODEL_FILE = 'all_isolation_forest_models.pkl'
models = joblib.load(MODEL_FILE)

# Buffer to collect sensor data points per sensor_id
sensor_data = {}
MAX_BUFFER_SIZE = 20

# Connect to Postgres
conn = psycopg2.connect(
    host=PG_HOST, port=PG_PORT, dbname=PG_DB,
    user=PG_USER, password=PG_PASS
)
conn.autocommit = True
cur = conn.cursor()

def unix_to_rfc3339(ts):
    dt = datetime.fromtimestamp(float(ts), tz=timezone.utc)
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")

def insert_anomaly(sensor_id, value, topic, anomaly_payload):
    try:
        cur.execute(
            """
            INSERT INTO anomaly_event (property_id, sensor_value, topic, anomaly_type, severity, extra)
            VALUES (
                (SELECT property_id FROM sensor_property WHERE sensor_id = %s LIMIT 1),
                %s, %s, %s, %s, %s::jsonb
            )
            """,
            (sensor_id, value, topic, 'isolation_forest', 'warning', json.dumps(anomaly_payload))
        )
        print(f"Inserted anomaly into DB for sensor_id {sensor_id}")
    except Exception as e:
        print(f"DB insert error: {e}")

def on_connect(client, userdata, flags, rc):
    print(f"Connected to MQTT broker with result code {rc}")
    client.subscribe(MQTT_TOPIC_SENSOR)
    print(f"Subscribed to topic: {MQTT_TOPIC_SENSOR}")

def on_message(client, userdata, msg):
    global sensor_data

    try:
        payload = json.loads(msg.payload.decode())
        value = payload.get("value")
        meta = payload.get("meta", {})

        sensor_id = meta.get("sensor_id")
        sensor_name = meta.get("sensor_name")  # still used for ML model lookup

        if sensor_id is None or sensor_name is None or value is None:
            return

        # Keep buffer of recent readings per sensor_id
        sensor_data.setdefault(sensor_id, []).append(value)
        if len(sensor_data[sensor_id]) > MAX_BUFFER_SIZE:
            sensor_data[sensor_id].pop(0)

        if len(sensor_data[sensor_id]) == MAX_BUFFER_SIZE:
            df = pd.DataFrame(sensor_data[sensor_id], columns=["value"])
            model = models.get(sensor_name)  # models are keyed by sensor_name
            if model is None:
                print(f"No model for sensor: {sensor_name}")
                return

            preds = model.predict(df)
            if preds[-1] == -1:
                sensor_timestamp = meta.get("timestamp") or payload.get("timestamp") or time.time()
                anomaly_payload = {
                    "timestamp": unix_to_rfc3339(sensor_timestamp),
                    "sensor_id": sensor_id,
                    "sensor_name": sensor_name,
                    "value": value,
                    "topic": msg.topic,
                    "meta": meta
                }
                print(f"Anomaly detected: {anomaly_payload}")

                # Publish to MQTT
                client.publish(MQTT_TOPIC_ANOMALY, json.dumps(anomaly_payload))

                # Insert into Postgres
                insert_anomaly(sensor_id, value, msg.topic, anomaly_payload)

    except Exception as e:
        print(f"Error processing message: {e}")

def main():
    client = Client(protocol=MQTTv311)
    client.on_connect = on_connect
    client.on_message = on_message

    client.connect(MQTT_BROKER, MQTT_PORT, 60)
    client.loop_forever()

if __name__ == "__main__":
    print("Starting MQTT anomaly detector (real-time)...")
    main()
