
import paho.mqtt.client as mqtt
import pandas as pd
import numpy as np
import json
import os
import threading
import queue
import hashlib
import time
from datetime import datetime
from dotenv import load_dotenv

# Configure logging (file and console)
import logging
logger = logging.getLogger("cleaning")
logger.setLevel(logging.INFO)
file_handler = logging.FileHandler("mqtt_cleaned_data.log")
file_handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
console_handler = logging.StreamHandler()
console_handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
logger.addHandler(file_handler)
logger.addHandler(console_handler)


# MQTT configuration
BROKER = os.getenv("MQTT_BROKER", "localhost")
PORT = int(os.getenv("MQTT_PORT", 1883))
TOPIC = "#"  # Subscribe to all topics
PUBLISH_TOPIC = os.getenv("MQTT_TOPIC", "raspberrypi/cleaned")


# Store incoming messages in a thread-safe queue
BATCH_SIZE = 1000
PROCESS_INTERVAL = 10  # seconds
message_queue = queue.Queue()

# Load cleaning parameters from .env or use defaults
load_dotenv()
PARAMETERS = [p.strip() for p in os.getenv('PARAMETERS', 'temperature,pressure,humidity,vibration').split(',')]


# Generate a unique ID for each message
def generate_unique_id(flat):
    base = f"{flat.get('topic','')}_{flat.get('timestamp','')}_{flat.get('value','')}"
    return hashlib.sha256(base.encode()).hexdigest()

# MQTT callbacks
def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print(f"Connected to MQTT broker at {BROKER}:{PORT}")
        client.subscribe(TOPIC)
        print(f"Subscribed to all topics: {TOPIC}")
    else:
        print(f"Failed to connect, return code {rc}")

def on_message(client, userdata, msg):
    try:
        payload = msg.payload.decode()
        data = json.loads(payload)
        def process_single_message(data_item, topic):
            flat = {
                'topic': topic,
                'timestamp': data_item.get('timestamp'),
                'value': data_item.get('value'),
            }
            meta = data_item.get('meta', {})
            for k, v in meta.items():
                flat[k] = v
            flat['unique_id'] = generate_unique_id(flat)
            message_queue.put(flat)
            logger.info(f"Received and buffered: {flat}")
            print(f"[CLEANING] Buffered message from topic {topic} at {flat.get('timestamp')}")
        if isinstance(data, list):
            for item in data:
                if isinstance(item, dict):
                    process_single_message(item, msg.topic)
                else:
                    logger.error(f"List item is not a dict: {item}")
        elif isinstance(data, dict):
            process_single_message(data, msg.topic)
        else:
            logger.error(f"Received data is neither dict nor list: {data}")
    except Exception as e:
        logger.error(f"Error processing message: {e}")
        print(f"[CLEANING] Error processing message: {e}")


# Helper function to process and clear the batch from the queue
def process_and_clear_batch(mqtt_client, batch=None):
    if batch is None:
        return
    print(f"[CLEANING] Processing batch of {len(batch)} messages...")
    df = pd.DataFrame(batch)
    print("[CLEANING] RAW DATA:")
    print(df.to_string(index=False))
    cleaned_df = clean_data(df)
    print("[CLEANING] CLEANED DATA:")
    print(cleaned_df.to_string(index=False))
    save_cleaned_data(cleaned_df, "cleaned_sensor_data.json", mqtt_client, PUBLISH_TOPIC)
    # Clear the JSON file after saving and publishing
    with open("cleaned_sensor_data.json", 'w') as f:
        json.dump([], f)
    print(f"[CLEANING] Cleared cleaned_sensor_data.json after batch processing.")

def clean_data(df):
    # 1. Convert all sensor readings in PARAMETERS to numeric (coerce errors to NaN)
    for param in PARAMETERS:
        if param in df.columns:
            df[param] = pd.to_numeric(df[param], errors='coerce')
    # 2. Remove invalid entries (pressure > 0, temperature > -273.15)
    if 'pressure' in PARAMETERS and 'pressure' in df.columns:
        df = df[df['pressure'] > 0].copy()
    if 'temperature' in PARAMETERS and 'temperature' in df.columns:
        df = df[df['temperature'] > -273.15].copy()
        # 3. Fill missing temperature with mean
        df['temperature'] = df['temperature'].fillna(df['temperature'].mean())
    # 4. Remove duplicates
    df = df.drop_duplicates()
    # 5. Standardize department_name
    if 'department_name' in df.columns:
        df['department_name'] = df['department_name'].str.strip().str.title()
    # 6. Filter outliers (humidity 0-100%)
    if 'humidity' in PARAMETERS and 'humidity' in df.columns:
        df = df[(df['humidity'] >= 0) & (df['humidity'] <= 100)]
    # 7. Fix data types
    if 'timestamp' in df.columns:
        df['timestamp'] = pd.to_datetime(df['timestamp'], errors='coerce', unit='s')

    # 8. Drop rows where timestamp is NaT or any critical field is NaN/missing
    critical_fields = ['timestamp', 'value', 'line', 'department', 'equipment', 'sensor_id', 'sensor_name', 'type']
    before_drop = len(df)
    for field in critical_fields:
        if field in df.columns:
            df = df[df[field].notna()]
    # Drop rows where timestamp is NaT (datetime NaT is notna() == False)
    if 'timestamp' in df.columns:
        df = df[~df['timestamp'].isna()]
    dropped = before_drop - len(df)
    if dropped > 0:
        print(f"[CLEANING] Dropped {dropped} records with missing/invalid critical fields.")
        logger.info(f"Dropped {dropped} records with missing/invalid critical fields.")
    print(f"[CLEANING] Cleaned data: {len(df)} records after cleaning.")
    logger.info(f"Cleaned data: {len(df)} records after cleaning.")
    return df



def save_cleaned_data(df, output_json_path, mqtt_client=None, publish_topic=None):
    # Create the file if it does not exist
    if not os.path.exists(output_json_path):
        with open(output_json_path, 'w') as f:
            json.dump([], f)
    df = df.reset_index(drop=True)
    df['timestamp'] = df['timestamp'].astype(str)
    cleaned_data = df.to_dict(orient='records')
    with open(output_json_path, 'w') as f:
        json.dump(cleaned_data, f, indent=4)
    print(f"[CLEANING] Data cleaned and saved to {output_json_path}")
    logger.info(f"Data cleaned and saved to {output_json_path}")
    # Publish cleaned data to MQTT if client and topic are provided
    if mqtt_client is not None and publish_topic is not None:
        try:
            payload = json.dumps(cleaned_data)
            mqtt_client.publish(publish_topic, payload)
            logger.info(f"Published cleaned data to MQTT topic: {publish_topic}")
            print(f"[CLEANING] Published cleaned data to MQTT topic: {publish_topic}")
        except Exception as e:
            logger.error(f"Failed to publish cleaned data to MQTT: {e}")
            print(f"[CLEANING] Failed to publish cleaned data to MQTT: {e}")

# Periodically save cleaned data every interval seconds


# Thread to process batches from the queue
def batch_processor(mqtt_client):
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
            process_and_clear_batch(mqtt_client, batch)
            batch.clear()
            last_process_time = time.time()

def main():
    print("[CLEANING] Starting MQTT data cleaning subscriber. Press Ctrl+C to stop and clean data.")
    client = mqtt.Client(protocol=mqtt.MQTTv311)
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(BROKER, PORT, 60)

    # Start batch processor thread
    batch_thread = threading.Thread(
        target=batch_processor,
        args=(client,),
        daemon=True
    )
    batch_thread.start()

    try:
        client.loop_forever()
    except KeyboardInterrupt:
        print("\n[CLEANING] Cleaning and saving buffered data...")
        # Drain the queue and process any remaining messages
        batch = []
        while not message_queue.empty():
            batch.append(message_queue.get())
        if batch:
            print(f"[CLEANING] Cleaning {len(batch)} buffered messages before exit...")
            process_and_clear_batch(client, batch)
        else:
            print("[CLEANING] No data received to clean.")

if __name__ == "__main__":
    main()
