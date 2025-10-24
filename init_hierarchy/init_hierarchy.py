import os
import psycopg2
import json
import uuid
from datetime import date
import time

CONFIG_PATH = "config.json"

def load_config():
    with open(CONFIG_PATH, "r") as f:
        return json.load(f)

config = load_config()

# Read DB connection info from environment variables
DB_NAME = os.getenv("DB_NAME", "P10IoTSolutions")
DB_USER = os.getenv("DB_USER", "p10user")
DB_PASSWORD = os.getenv("DB_PASSWORD", "p10user")
DB_HOST = os.getenv("DB_HOST", "postgres")
DB_PORT = int(os.getenv("DB_PORT", 5432))

# Wait for Postgres to be ready (useful in Docker)
for _ in range(10):
    try:
        print(DB_NAME, "name")
        print(DB_USER, "username")
        conn = psycopg2.connect(
            dbname=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD,
            host=DB_HOST,
            port=DB_PORT
        )
        break
    except psycopg2.OperationalError:
        print("Waiting for Postgres to be ready...")
        time.sleep(2)
else:
    raise Exception("Postgres is not available")

cur = conn.cursor()

def generate_sensor_id():
    return str(uuid.uuid4())[:8]

def insert_hierarchy(config):
    # Insert enterprise
    cur.execute(
        "INSERT INTO enterprise (name, description) VALUES (%s, %s) RETURNING enterprise_id",
        (config["enterprise_name"], config.get("enterprise_desc", ""))
    )
    enterprise_id = cur.fetchone()[0]

    # Insert a single plant (since your config has one plant)
    cur.execute(
        "INSERT INTO plant (enterprise_id, name, location) VALUES (%s, %s, %s) RETURNING plant_id",
        (enterprise_id, config["plant_id"], "")
    )
    plant_id = cur.fetchone()[0]

    # Iterate over lines
    for line in config["plant_structure"]["lines"]:
        cur.execute(
            "INSERT INTO line (plant_id, name, description) VALUES (%s, %s, %s) RETURNING line_id",
            (plant_id, line["line_name"], "")
        )
        line_id = cur.fetchone()[0]

        for dept in line["departments"]:
            cur.execute(
                "INSERT INTO department (line_id, name, description) VALUES (%s, %s, %s) RETURNING department_id",
                (line_id, dept["department_name"], "")
            )
            department_id = cur.fetchone()[0]

            for eq in dept["equipments"]:
                cur.execute(
                    "INSERT INTO equipment (department_id, name, type) VALUES (%s, %s, %s) RETURNING equipment_id",
                    (department_id, eq["equipment_name"], "")
                )
                equipment_id = cur.fetchone()[0]

                # Iterate over sensors
                for sensor in eq.get("sensors", []):
                    sensor_type = sensor["sensor_type"]
                    for signal in sensor.get("signals", []):
                        sensor_name = f"{sensor_type}_{signal}_sensor"
                        cur.execute(
                            """
                            INSERT INTO sensor (
                                equipment_id, sensor_type, model_number, serial_number, installed_date, description
                            ) VALUES (%s, %s, %s, %s, %s, %s) RETURNING sensor_id
                            """,
                            (
                                equipment_id,
                                sensor_type,
                                f"{sensor_type}_model",
                                generate_sensor_id(),
                                date.today(),
                                f"{sensor_name} on {eq['equipment_name']}"
                            )
                        )
                        sensor_id = cur.fetchone()[0]

                        # Insert default sensor_property
                        cur.execute(
                            """
                            INSERT INTO sensor_property (sensor_id, name, unit, sp_value, low_threshold, high_threshold)
                            VALUES (%s, %s, %s, %s, %s, %s)
                            """,
                            (sensor_id, signal, "unit", 50.0, 0.0, 100.0)
                        )

    conn.commit()
    print("Hierarchy initialized successfully!")

if __name__ == "__main__":
    insert_hierarchy(config)
    cur.close()
    conn.close()
