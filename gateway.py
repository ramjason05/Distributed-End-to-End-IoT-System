import json
import os
import sys
import time
from datetime import datetime, timezone

import paho.mqtt.client as mqtt
from dotenv import load_dotenv

load_dotenv()
sys.stdout.reconfigure(line_buffering=True)   # print logs immediately


MQTT_HOST = os.environ["MQTT_HOST"]
MQTT_PORT = int(os.getenv("MQTT_PORT", "8883"))
MQTT_TLS = os.getenv("MQTT_TLS", "auto").lower() 
MQTT_USER = os.getenv("MQTT_USER", "")
MQTT_PASS = os.getenv("MQTT_PASS", "")
MQTT_CLIENT_ID = os.getenv("MQTT_CLIENT_ID", "")
MQTT_TOPIC = os.getenv("MQTT_TOPIC", "cecs327/{device_id}/{sensor}")


PAYLOAD_MODE = os.getenv("PAYLOAD_MODE", "combined").lower()


UNITS = {"temperature": "C", "humidity": "%RH", "light": "raw_0_1023"}


def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code.is_failure:
        print(f"[gateway] broker REFUSED the connection: {reason_code} "
              "(check host, port, key/username/password)")
    else:
        print(f"[gateway] connected to {MQTT_HOST}:{MQTT_PORT}")


def make_client():
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                         client_id=MQTT_CLIENT_ID)
    if MQTT_USER or MQTT_PASS:
        client.username_pw_set(MQTT_USER, MQTT_PASS)
    if MQTT_TLS == "true" or (MQTT_TLS == "auto" and MQTT_PORT == 8883):
        client.tls_set()
    client.on_connect = on_connect
    client.connect(MQTT_HOST, MQTT_PORT, keepalive=60)
    client.loop_start()                       # network loop runs in a background thread
    return client


def build_messages(reading, ts):
    """This is where we send DataNiz Data"""
    clean = {k: v for k, v in reading.items() if v is not None}   # drop failed reads
    if not clean:
        return []
    #Manipulate the message to deliver to DataNiz
    return [(MQTT_TOPIC.format(device_id=DEVICE_ID, sensor="all"),
             {"device_id": DEVICE_ID, **clean, "timestamp": ts, **EXTRA_FIELDS})]


def main():
    client = make_client()
    print(f"[gateway] opening")

    sent = 0
    try:
        while True:
            line = """ Manipulate Script to send what we want now"""
            if not line.startswith("{"):
                continue
            try:
                reading = json.loads(line)
            except json.JSONDecodeError:
                print(f"[gateway] skipped bad line: {line}")
                continue

            ts = datetime.now(timezone.utc).isoformat()
            for topic, payload in build_messages(reading, ts):
                client.publish(topic, json.dumps(payload), qos=1)
                sent += 1
                print(f"[gateway] -> {topic}  {json.dumps(payload)}")
            print(f"[gateway] total messages sent: {sent}")
    except KeyboardInterrupt:
        print("\n[gateway] stopping")
    finally:
        ser.close()
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    sys.exit(main())


