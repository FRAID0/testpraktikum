# mqtt_consumer_to_db.py
import json
import paho.mqtt.client as mqtt
from datetime import datetime
import pyodbc
import os

# Lecture des variables d'environnement pour SQL Server
SQL_SERVER = os.getenv("SQL_SERVER", "sqlserver")  # nom du service Docker ou host.docker.internal
SQL_DB = os.getenv("SQL_DB", "SmartFactory")
SQL_USER = os.getenv("SQL_USER", "sa")
SQL_PASSWORD = os.getenv("SQL_PASSWORD", "YourStrong!Pass123")
SQL_PORT = os.getenv("SQL_PORT", "1433")

# Chaîne de connexion adaptée pour Docker
CONN_STR = (
    f"DRIVER={{ODBC Driver 18 for SQL Server}};"
    f"SERVER={SQL_SERVER},{SQL_PORT};"
    f"DATABASE={SQL_DB};"
    f"UID={SQL_USER};"
    f"PWD={SQL_PASSWORD};"
    f"Encrypt=yes;"
    f"TrustServerCertificate=yes;"
    f"Connection Timeout=30;"
)

def insert_sensor_data(sensor_name, measured_value, unit, measured_at):
    try:
        with pyodbc.connect(CONN_STR, autocommit=True) as conn:
            cursor = conn.cursor()
            sql = """
                INSERT INTO dbo.SensorData (sensor_name, measured_value, unit, measured_at)
                VALUES (?, ?, ?, ?)
            """
            cursor.execute(sql, sensor_name, float(measured_value), unit, measured_at)
    except Exception as e:
        print("Error inserting data:", e)

def on_connect(client, userdata, flags, rc):
    print("Connected to MQTT broker, rc=", rc)
    client.subscribe("sensors/#")

def on_message(client, userdata, msg):
    try:
        payload = json.loads(msg.payload.decode("utf-8"))
        measured_at = payload.get("measured_at")
        if measured_at:
            measured_at = datetime.fromisoformat(measured_at)
        else:
            measured_at = datetime.utcnow()
        insert_sensor_data(payload["sensor_name"], payload["measured_value"], payload.get("unit"), measured_at)
        print("Inserted:", payload["sensor_name"], payload["measured_value"])
    except Exception as e:
        print("Error processing message:", e)

if __name__ == "__main__":
    broker = os.getenv("MQTT_BROKER", "mosquitto")
    port = int(os.getenv("MQTT_PORT", 1883))

    client = mqtt.Client(client_id="", protocol=mqtt.MQTTv311, transport="tcp")
    client.on_connect = on_connect
    client.on_message = on_message

    client.connect(broker, port, 60)
    client.loop_forever()
