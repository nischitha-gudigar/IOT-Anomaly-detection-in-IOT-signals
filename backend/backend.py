import json
import mysql.connector
import paho.mqtt.client as mqtt
import os

# MQTT Configuration
BROKER = "mosquitto"
TOPIC = "sensor/data"

# MySQL Configuration
db_config = {
    "host": "mysql", # service name in docker-compose
    'user': os.getenv('MYSQL_USER', 'iotuser'),
    'password': os.getenv('MYSQL_PASSWORD', 'iotpass'),
    'host': os.getenv('MYSQL_HOST', 'mysql'),
    'database': os.getenv('MYSQL_DATABASE', 'iot_data'),
}

# Connect to MySQL
conn = mysql.connector.connect(**db_config)
cursor = conn.cursor()

# Create table if not exists
cursor.execute("""
    CREATE TABLE IF NOT EXISTS sensor_readings (
        id INT AUTO_INCREMENT PRIMARY KEY,
        temperature FLOAT,
        humidity FLOAT,
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
""")
conn.commit()

# MQTT Callback
def on_connect(client, userdata, flags, rc):
    print("Connected to MQTT broker with result code", rc)
    client.subscribe(TOPIC)

def on_message(client, userdata, msg):
    print("Received message:", msg.payload.decode())
    try:
        data = json.loads(msg.payload.decode())
        cursor.execute(
            "INSERT INTO sensor_readings (temperature, humidity) VALUES (%s, %s)",
            (data["temperature"], data["humidity"])
        )
        conn.commit()
        print("Inserted into DB:", data)
    except Exception as e:
        print("Failed to insert:", e)

# MQTT Setup
client = mqtt.Client()
client.on_connect = on_connect
client.on_message = on_message

client.connect(BROKER, 1883, 60)
client.loop_forever()
