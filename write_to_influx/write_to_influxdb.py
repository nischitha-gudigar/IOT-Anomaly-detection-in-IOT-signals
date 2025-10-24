# Copy of the InfluxDB writer script moved from influxdb module
# See README.MD for usage

import os
import json
import threading
import time
import queue
from datetime import datetime, timezone


import paho.mqtt.client as mqtt
from influxdb_client import InfluxDBClient, Point, WritePrecision
from influxdb_client.client.write_api import SYNCHRONOUS

BROKER = os.getenv("MQTT_BROKER", "mosquitto")
PORT = int(os.getenv("MQTT_PORT", 1883))
TOPIC = "#"
INFLUXDB_URL = os.getenv("INFLUXDB_URL", "http://localhost:8086")
INFLUXDB_TOKEN = os.getenv("INFLUXDB_TOKEN", "my-token")
INFLUXDB_ORG = os.getenv("INFLUXDB_ORG", "my-org")
INFLUXDB_BUCKET = os.getenv("INFLUXDB_BUCKET", "raw_sensor_data")

messages = []
messages_lock = threading.Lock()
message_queue = queue.Queue()
BATCH_SIZE = 1000
PROCESS_INTERVAL = 5  # seconds

def unix_to_rfc3339(ts):
    dt = datetime.fromtimestamp(float(ts), tz=timezone.utc)
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")

def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print(f"[INFLUX] Connected to MQTT broker at {BROKER}:{PORT}")
        client.subscribe(TOPIC)
        print(f"[INFLUX] Subscribed to topic: {TOPIC}")
    else:
        print(f"[INFLUX] Failed to connect, return code {rc}")

def on_message(client, userdata, msg):
    try:
        payload = msg.payload.decode()
        data = json.loads(payload)
        print(f"[INFLUX] Fetched message from MQTT: {payload}")
        if isinstance(data, list):
            for item in data:
                message_queue.put(item)
        else:
            message_queue.put(data)
        print(f"[INFLUX] Buffered {len(data) if isinstance(data, list) else 1} records from topic {msg.topic}")
    except Exception as e:
        print(f"[INFLUX] Error processing MQTT message: {e}")

def write_to_influxdb():
    client = InfluxDBClient(url=INFLUXDB_URL, token=INFLUXDB_TOKEN, org=INFLUXDB_ORG)
    # Check if bucket exists, create if not
    buckets_api = client.buckets_api()
    bucket_obj = buckets_api.find_bucket_by_name(INFLUXDB_BUCKET)
    if not bucket_obj:
        buckets_api.create_bucket(bucket_name=INFLUXDB_BUCKET, org=INFLUXDB_ORG)
        print(f"[INFLUX] Bucket '{INFLUXDB_BUCKET}' created.")
    else:
        print(f"[INFLUX] Bucket '{INFLUXDB_BUCKET}' already exists.")

    write_api = client.write_api(write_options=SYNCHRONOUS)
    batch = []
    last_process_time = time.time()
    while True:
        try:
            item = message_queue.get(timeout=1)
            batch.append(item)
        except queue.Empty:
            pass
        now = time.time()
        if len(batch) >= BATCH_SIZE or (batch and (now - last_process_time) >= PROCESS_INTERVAL):
            seen = set()
            unique_batch = []
            for row in batch:
                key = f"{row.get('topic','')}_{row.get('timestamp','')}_{row.get('sensor_id','')}_{row.get('value','')}"
                if key not in seen:
                    seen.add(key)
                    unique_batch.append(row)
            print(f"[INFLUX] Writing {len(unique_batch)} unique records to InfluxDB (from {len(batch)} in batch)...")
            for row in unique_batch:
                try:
                    meta = row.get("meta", {})
                    point = (
                        Point("raw_sensor_data")
                        .tag("plt", meta.get("plant", ""))
                        .tag("ln", meta.get("line", ""))
                        .tag("dept", meta.get("department", ""))
                        .tag("eqp", meta.get("equipment", ""))
                        .tag("sid", meta.get("sensor_id", ""))
                        .tag("snm", meta.get("sensor_name", ""))
                        .tag("type", meta.get("type", ""))
                        .field("value", float(row["value"]))
                        .time(unix_to_rfc3339(row["timestamp"]), WritePrecision.S)
                    )
                    write_api.write(bucket=INFLUXDB_BUCKET, org=INFLUXDB_ORG, record=point)
                    print(f"[INFLUX] Saved record: {row}")
                except Exception as e:
                    print(f"[INFLUX] Error writing record to InfluxDB: {e}")
            batch.clear()
            last_process_time = time.time()
            print("[INFLUX] Batch write complete.")
    client.close()

def main():
    mqtt_client = mqtt.Client(protocol=mqtt.MQTTv311)
    mqtt_client.on_connect = on_connect
    mqtt_client.on_message = on_message
    mqtt_client.connect(BROKER, PORT, 60)

    influx_thread = threading.Thread(target=write_to_influxdb, daemon=True)
    influx_thread.start()

    try:
        mqtt_client.loop_forever()
    except KeyboardInterrupt:
        print("[INFLUX] Exiting...")

if __name__ == "__main__":
    main()
