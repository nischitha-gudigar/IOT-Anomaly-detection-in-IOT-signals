import asyncio
import json
import random
import time
import uuid
import signal
import csv
import os
import argparse
import psycopg2
import paho.mqtt.client as mqtt

CONFIG_PATH = "config.json"
ENABLE_CSV_SAVE = True

# Load config
def load_config():
    with open(CONFIG_PATH, "r") as f:
        return json.load(f)

config = load_config()

# Environment-configurable settings for Docker
BROKER = os.getenv("MQTT_BROKER", config.get("mqtt_broker", "mosquitto"))
PORT = int(os.getenv("MQTT_PORT", config.get("mqtt_port", 1883)))
BASE_RANGES = config.get("base_ranges", {})
GLOBAL_ANOMALY_RATE = float(os.getenv("ANOMALY_RATE", config.get("anomaly_rate", 0.01)))

DB_NAME = os.getenv("DB_NAME", "P10IoTSolutions")
DB_USER = os.getenv("DB_USER", "p10user")
DB_PASSWORD = os.getenv("DB_PASSWORD", "p10user")
DB_HOST = os.getenv("DB_HOST", "postgres")
DB_PORT = int(os.getenv("DB_PORT", 5432))

# MQTT publisher
class AsyncMQTTPublisher:
    def __init__(self, broker, port, max_retries=10, delay=2):
        self.client = mqtt.Client()
        for _ in range(max_retries):
            try:
                self.client.connect(broker, port, 60)
                break
            except Exception:
                print(f"Waiting for MQTT broker {broker}:{port}...")
                time.sleep(delay)
        self.client.loop_start()

    def publish(self, topic, payload):
        self.client.publish(topic, json.dumps(payload))

    def stop(self):
        self.client.loop_stop()
        self.client.disconnect()

# Simulate sensor reading
def simulate_value(sensor):
    if sensor["type"] == "digital":
        return random.choice([0, 1])
    else:  # analog
        base = random.uniform(sensor.get("min", 0), sensor.get("max", 100))
        noise = base * random.uniform(-0.02, 0.02)
        return round(base + noise, 2)

# Apply anomaly
def apply_anomaly(value, anomaly_type, meta):
    if value is None:
        return None
    if anomaly_type == "spike":
        return value * random.uniform(2, 4)
    elif anomaly_type == "drift":
        return value + random.uniform(5, 10)
    elif anomaly_type == "stuck":
        return meta.get("last_value", value)
    elif anomaly_type == "dropout":
        return None
    return value

# CSV storage
collected_data = []

def write_csv(filename):
    with open(filename, "w", newline='') as f:
        print(f"Writing CSV to {filename}...")
        writer = csv.DictWriter(f, fieldnames=[
            "timestamp", "value", "plant", "line", "department", "equipment",
            "sensor_id", "sensor_name", "type"
        ])
        writer.writeheader()
        writer.writerows(collected_data)
    print(f"Saved {len(collected_data)} records to {filename}")

# Fetch hierarchy from PostgreSQL with retry
def build_sensors_from_db(max_retries=10, delay=2):
    for attempt in range(max_retries):
        try:
            conn = psycopg2.connect(
                dbname=DB_NAME,
                user=DB_USER,
                password=DB_PASSWORD,
                host=DB_HOST,
                port=DB_PORT
            )
            break
        except psycopg2.OperationalError:
            print(f"Waiting for Postgres at {DB_HOST}:{DB_PORT}...")
            time.sleep(delay)
    else:
        raise Exception("Postgres not available")

    sensors = []
    cur = conn.cursor()
    cur.execute("""
        SELECT
            p.name AS plant, l.name AS line, d.name AS department,
            e.name AS equipment, s.sensor_id, s.sensor_type,
            sp.property_id, sp.name AS property_name
        FROM sensor s
        JOIN equipment e ON s.equipment_id = e.equipment_id
        JOIN department d ON e.department_id = d.department_id
        JOIN line l ON d.line_id = l.line_id
        JOIN plant p ON l.plant_id = p.plant_id
        JOIN sensor_property sp ON sp.sensor_id = s.sensor_id
    """)
    rows = cur.fetchall()
    for row in rows:
        plant, line, dept, eqp, sensor_id, sensor_type, prop_id, prop_name = row
        sensor_range = BASE_RANGES.get(prop_name.lower(), [0, 100]) 
        sensors.append({
            "plant": plant,
            "line": line,
            "department": dept,
            "equipment": eqp,
            "sensor_id": sensor_id,
            "sensor_name": prop_name,
            "type": "analog" if sensor_type != "digital" else "digital",
            "sampling_interval": 1.0,
            "anomaly_rate": GLOBAL_ANOMALY_RATE,
            "min": sensor_range[0] ,
            "max": sensor_range[1]
        })
    cur.close()
    conn.close()
    return sensors

# Sensor simulation task
async def sensor_task(sensor_meta, publisher):
    last_value = None
    topic = f"{sensor_meta['plant']}/{sensor_meta['line']}/{sensor_meta['department']}/{sensor_meta['equipment']}/{sensor_meta['sensor_id']}"
    anomaly_types = ["spike", "drift", "stuck", "dropout"]
    while True:
        value = simulate_value(sensor_meta)
        if random.random() < sensor_meta.get("anomaly_rate", GLOBAL_ANOMALY_RATE):
            anomaly_type = random.choice(anomaly_types)
            value = apply_anomaly(value, anomaly_type, {"last_value": last_value})
        if value is not None:
            current_time = time.time_ns() / 1e9
            payload = {
                "timestamp": current_time,
                "value": value,
                "meta": {
                    "line": sensor_meta["line"],
                    "department": sensor_meta["department"],
                    "equipment": sensor_meta["equipment"],
                    "sensor_id": sensor_meta["sensor_id"],
                    "sensor_name": sensor_meta["sensor_name"],
                    "type": sensor_meta["type"]
                }
            }
            publisher.publish(topic, payload)
            print(f"[{topic}] => {json.dumps(payload)}", flush=True)
            if ENABLE_CSV_SAVE:
                collected_data.append({
                    "timestamp": payload["timestamp"],
                    "value": payload["value"],
                    "plant": sensor_meta["plant"],
                    "line": sensor_meta["line"],
                    "department": sensor_meta["department"],
                    "equipment": sensor_meta["equipment"],
                    "sensor_id": sensor_meta["sensor_id"],
                    "sensor_name": sensor_meta["sensor_name"],
                    "type": sensor_meta["type"],
                })
        last_value = value
        await asyncio.sleep(sensor_meta["sampling_interval"])

# Main simulation
async def main(num_sensors=None):
    publisher = AsyncMQTTPublisher(BROKER, PORT)
    sensors = build_sensors_from_db()
    if num_sensors:
        sensors = sensors[:num_sensors]
    tasks = [asyncio.create_task(sensor_task(sensor, publisher)) for sensor in sensors]

    try:
        await asyncio.gather(*tasks)
    except asyncio.CancelledError:
        print("Cancelled simulation, cleaning up...")
        for task in tasks:
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
    finally:
        publisher.stop()
        pass
        # if ENABLE_CSV_SAVE:
        #     write_csv("sensor_data.csv")

# Entry point
if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--num-sensors", type=int, default=None, help="Limit number of sensors to simulate")
    args = parser.parse_args()

    loop = asyncio.get_event_loop()
    shutdown_event = asyncio.Event()

    def shutdown_signal():
        print("\nReceived stop signal, shutting down...")
        shutdown_event.set()

    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, shutdown_signal)

    async def runner():
        task = asyncio.create_task(main(args.num_sensors))
        await shutdown_event.wait()
        print("Shutdown event triggered, cancelling main task...")
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            print("Main task cancelled")
        
        # ✅ Always write CSV on shutdown
        if ENABLE_CSV_SAVE and collected_data:
            await asyncio.sleep(0.5)  # allow final samples to be appended
            print("Saving sensor_data.csv before exit...")
            write_csv("sensor_data.csv")
            print("✅ CSV written successfully!")

    try:
        loop.run_until_complete(runner())
    except KeyboardInterrupt:
        print("KeyboardInterrupt caught, exiting")
    finally:
        loop.close()
