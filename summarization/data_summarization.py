# Utility: Convert list of dicts to DataFrame
def convert_to_dataframe(data):
    df = pd.DataFrame(data)
    # Only convert timestamp if present
    if 'timestamp' in df.columns:
        df['timestamp'] = pd.to_datetime(df['timestamp'], errors='coerce')
    return df

import os
import json
import pandas as pd
from dotenv import load_dotenv
from datetime import datetime
import paho.mqtt.client as mqtt
import threading
import logging
import time
import queue


# Logging setup (file and console)
import logging
logger = logging.getLogger("summarization")
logger.setLevel(logging.INFO)
file_handler = logging.FileHandler("mqtt_summarization.log")
file_handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
console_handler = logging.StreamHandler()
console_handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
logger.addHandler(file_handler)
logger.addHandler(console_handler)

# MQTT config
load_dotenv()
BROKER = os.getenv("MQTT_BROKER", "localhost")
PORT = int(os.getenv("MQTT_PORT", 1883))
SUB_TOPIC = os.getenv("MQTT_TOPIC", "raspberrypi/cleaned")
PUB_TOPIC = "rasberrypi/summarized"

BATCH_SIZE = 1000
PROCESS_INTERVAL = 10  # seconds
message_queue = queue.Queue()

def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print(f"[SUMMARIZATION] Connected to MQTT broker at {BROKER}:{PORT}")
        client.subscribe(SUB_TOPIC)
        print(f"[SUMMARIZATION] Subscribed to topic: {SUB_TOPIC}")
        logger.info(f"Connected and subscribed to {SUB_TOPIC}")
    else:
        print(f"[SUMMARIZATION] Failed to connect, return code {rc}")
        logger.error(f"Failed to connect, return code {rc}")

def on_message(client, userdata, msg):
    try:
        payload = msg.payload.decode()
        data = json.loads(payload)
        if isinstance(data, list):
            for item in data:
                message_queue.put(item)
        else:
            message_queue.put(data)
        logger.info(f"Received and buffered {len(data) if isinstance(data, list) else 1} cleaned records from MQTT.")
        print(f"[SUMMARIZATION] Buffered {len(data) if isinstance(data, list) else 1} cleaned records from topic {msg.topic}")
    except Exception as e:
        logger.error(f"Error processing MQTT message: {e}")
        print(f"[SUMMARIZATION] Error processing MQTT message: {e}")
def summarize_data(df):
    # Only summarize if there is data
    if df.empty:
        print("[SUMMARIZATION] No data to summarize.")
        logger.info("No data to summarize.")
        return pd.DataFrame()
    # Group by all required columns
    group_cols = [col for col in ['topic', 'line', 'department', 'equipment', 'sensor_id', 'sensor_name', 'type'] if col in df.columns]
    # If timestamp is present, resample by 5 min windows
    if 'timestamp' in df.columns:
        df = df.sort_values('timestamp')
        df = df.set_index('timestamp')
        results = []
        for keys, group in df.groupby(group_cols):
            resampled = group.resample('5min')
            for ts, window in resampled:
                if window.empty:
                    continue
                d = {}
                for i, col in enumerate(group_cols):
                    d[col] = keys[i] if isinstance(keys, tuple) else keys
                d['window_start'] = ts.strftime('%Y-%m-%d %H:%M')
                d['window_end'] = (ts + pd.Timedelta(minutes=5)).strftime('%Y-%m-%d %H:%M')
                if 'value' in window.columns:
                    d['value_mean'] = window['value'].mean()
                    d['value_min'] = window['value'].min()
                    d['value_max'] = window['value'].max()
                    std = window['value'].std()
                    d['value_std'] = 0 if pd.isna(std) else std
                    d['value_range'] = window['value'].max() - window['value'].min()
                results.append(d)
        return pd.DataFrame(results)
    else:
        # If no timestamp, just group and aggregate
        agg = df.groupby(group_cols).agg(['mean', 'min', 'max', 'std', 'count'])
        agg.columns = ['_'.join(col).strip() for col in agg.columns.values]
        return agg.reset_index()


def save_summarized_data(df_resampled, output_json_path, mqtt_client=None, publish_topic=None):
    df_resampled = df_resampled.reset_index(drop=True)
    summarized_data = df_resampled.to_dict(orient='records')
    with open(output_json_path, 'w') as f:
        json.dump(summarized_data, f, indent=4, default=str)
    print(f"[SUMMARIZATION] Data successfully summarized and saved to {output_json_path}")
    logger.info(f"Data summarized and saved to {output_json_path}")



def get_last_processed_timestamp(checkpoint_file):
    if not os.path.exists(checkpoint_file):
        return None
    with open(checkpoint_file, 'r') as f:
        ts = f.read().strip()
        if ts:
            return pd.to_datetime(ts)
        return None

def set_last_processed_timestamp(checkpoint_file, timestamp):
    with open(checkpoint_file, 'w') as f:
        f.write(str(timestamp))



# Batch processor thread: process 1000 records or every 10s
def batch_processor(output_json_file, checkpoint_file):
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
            print(f"[SUMMARIZATION] Processing batch of {len(batch)} records...")
            df = convert_to_dataframe(batch)
            # Only summarize new records
            last_ts = get_last_processed_timestamp(checkpoint_file)
            if last_ts is not None and 'timestamp' in df.columns:
                df = df[df['timestamp'] > last_ts]
            if not df.empty:
                summarized_df = summarize_data(df)
                save_summarized_data(summarized_df, output_json_file)
                # Update checkpoint
                if 'timestamp' in df.columns:
                    max_ts = df['timestamp'].max()
                    set_last_processed_timestamp(checkpoint_file, max_ts)
            batch.clear()
            last_process_time = time.time()

def main():
    output_json_file = 'summarized_data.json'
    checkpoint_file = 'summarization_checkpoint.txt'
    print("[SUMMARIZATION] Starting MQTT data summarization subscriber. Press Ctrl+C to stop and summarize data.")
    client = mqtt.Client(protocol=mqtt.MQTTv311)
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(BROKER, PORT, 60)

    # Start batch processor thread
    batch_thread = threading.Thread(
        target=batch_processor,
        args=(output_json_file, checkpoint_file),
        daemon=True
    )
    batch_thread.start()

    try:
        client.loop_forever()
    except KeyboardInterrupt:
        print("\n[SUMMARIZATION] Summarizing and saving buffered data...")
        # Drain the queue and process any remaining messages
        batch = []
        while not message_queue.empty():
            batch.append(message_queue.get())
        if batch:
            print(f"[SUMMARIZATION] Summarizing {len(batch)} buffered cleaned records before exit...")
            df = convert_to_dataframe(batch)
            summarized_df = summarize_data(df)
            save_summarized_data(summarized_df, output_json_file)
        else:
            print("[SUMMARIZATION] No data received to summarize.")
        logger.info("Script terminated by user.")

if __name__ == '__main__':
    main()
