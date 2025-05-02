import paho.mqtt.client as mqtt
import time
import json
import random

BROKER = "mosquitto"
PORT = 1883
TOPIC = "sensor/data"

print("=== Simulator started ===", flush=True)


def on_connect(client, userdata, flags, rc):
    print(f"[Simulator] Connected with result code {rc}")

def simulate_sensor_data():
    return {
        "temperature": round(random.uniform(20, 30), 2),
        "humidity": round(random.uniform(30, 60), 2),
        "timestamp": time.time()
    }

client = mqtt.Client()
client.on_connect = on_connect

print("[Simulator] Connecting to MQTT broker...")
try:
    client.connect(BROKER, PORT, 60)
except Exception as e:
    print(f"[Simulator] Connection failed: {e}")
    exit(1)

client.loop_start()
print("[Simulator] Starting publish loop...")

try:
    while True:
        payload = json.dumps(simulate_sensor_data())
        result = client.publish(TOPIC, payload)
        print(f"[Simulator] Published: {payload}")
        time.sleep(5)
except KeyboardInterrupt:
    print("[Simulator] Interrupted")
finally:
    client.loop_stop()
    client.disconnect()
    print("[Simulator] Disconnected cleanly")
