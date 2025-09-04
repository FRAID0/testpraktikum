# mqtt_publisher_limited.py
import time, json, random
import argparse
import paho.mqtt.client as mqtt
from datetime import datetime

# liste des capteurs (sensor_name, ref_value, unit)
SENSORS = [
 ("Température_Chaudière", 810.0, "°C"),
 ("Pression_Pompe", 5.0, "bar"),
 ("Température_Four", 450.0, "°C"),
 ("Pression_Hydraulique", 120.0, "psi"),
 ("Température_Refroidisseur", 12.0, "°C"),
 ("Niveau_Reservoir_A", 75.0, "%"),
 ("Niveau_Reservoir_B", 40.0, "%"),
 ("Débit_Eau_Entrée", 3.5, "m3/h"),
 ("Débit_Air_Compressé", 250.0, "l/min"),
 ("Niveau_Huile", 60.0, "%"),
 ("Tension_Ligne_1", 230.0, "V"),
 ("Tension_Ligne_2", 400.0, "V"),
 ("Courant_Moteur_A", 15.0, "A"),
 ("Vibration_Moteur_B", 1.2, "mm/s"),
 ("Vibration_Moteur_C", 3.5, "mm/s"),
]

def generate_value(ref, sigma_rel=0.005, p_anom=0.05):
    if random.random() < p_anom:
        # anomaly: drift or spike
        if random.random() < 0.6:
            factor = 1 + random.uniform(-0.2, 0.2)  # ±20% drift
            return round(ref * factor, 4)
        else:
            spike = random.choice([-1, 1]) * ref * random.uniform(0.05, 0.5)
            return round(ref + spike, 4)
    else:
        sigma = abs(ref) * sigma_rel
        return round(random.gauss(ref, sigma), 4)

def main(broker='localhost', port=1883, interval=2.0, count=100):
    client = mqtt.Client()
    client.connect(broker, port, 60)
    client.loop_start()
    try:
        messages_sent = 0
        while messages_sent < count:
            for (name, ref, unit) in SENSORS:
                if messages_sent >= count:
                    break
                val = generate_value(ref)
                payload = {
                    "sensor_name": name,
                    "measured_value": val,
                    "unit": unit,
                    "measured_at": datetime.utcnow().isoformat()
                }
                topic = f"sensors/{name}"
                client.publish(topic, json.dumps(payload), qos=0)
                messages_sent += 1
                # délai entre les capteurs
                time.sleep(interval / len(SENSORS))
    finally:
        client.loop_stop()
        client.disconnect()
        print(f"[PUBLISHER] Done: {messages_sent} messages sent")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--broker", default="localhost")
    parser.add_argument("--port", type=int, default=1883)
    parser.add_argument("--interval", type=float, default=2.0,
                        help="seconds between samples per sensor (approx)")
    parser.add_argument("--count", type=int, default=100,
                        help="total number of messages to publish")
    args = parser.parse_args()
    main(broker=args.broker, port=args.port, interval=args.interval, count=args.count)
