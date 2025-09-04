# subscriber_print.py
import paho.mqtt.client as mqtt

BROKER = "localhost"
PORT = 1883
TOPIC = "sensors/#"

def on_connect(client, userdata, flags, rc):
    print("[SUBSCRIBER] connected rc=", rc)
    client.subscribe(TOPIC)
    print("[SUBSCRIBER] subscribed to", TOPIC)

def on_subscribe(client, userdata, mid, granted_qos):
    print("[SUBSCRIBER] on_subscribe mid:", mid, "qos:", granted_qos)

def on_message(client, userdata, msg):
    print("[SUBSCRIBER] RECEIVED:", msg.topic, msg.payload.decode())

def on_disconnect(client, userdata, rc):
    print("[SUBSCRIBER] disconnected rc=", rc)

client = mqtt.Client()
client.on_connect = on_connect
client.on_subscribe = on_subscribe
client.on_message = on_message
client.on_disconnect = on_disconnect

client.connect(BROKER, PORT, 60)
client.loop_forever()
