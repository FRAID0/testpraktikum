# publisher_one_shot.py
import json
import time
import paho.mqtt.client as mqtt
from datetime import datetime

BROKER = "localhost"
PORT = 1883
TOPIC = "sensors/test"

def on_connect(client, userdata, flags, rc):
    print("[PUBLISHER] connected with rc:", rc)

def on_publish(client, userdata, mid):
    print("[PUBLISHER] on_publish mid:", mid)

client = mqtt.Client()
client.on_connect = on_connect
client.on_publish = on_publish

client.connect(BROKER, PORT, 60)
client.loop_start()

payload = {
    "sensor_name": "Test_Sensor",
    "measured_value": 42.5,
    "unit": "units",
    "measured_at": datetime.utcnow().isoformat()
}

ret = client.publish(TOPIC, json.dumps(payload))
print("[PUBLISHER] publish result:", ret)  # affiche (result, mid)
# laisse le temps à paho d'envoyer
time.sleep(1)

client.loop_stop()
client.disconnect()
print("[PUBLISHER] done")
