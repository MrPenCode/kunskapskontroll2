"""
mqtt_subscriber.py
Prenumererar på MQTT-topic och lagrar sensordata i en CSV-fil.
En rad per datapunkt.
"""

import json
import csv
import ssl
import os
import paho.mqtt.client as mqtt
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

# ============================================================
# MQTT-konfiguration laddas från .env-fil
# ============================================================
BROKER_URL = os.getenv("BROKER_URL")
BROKER_PORT = int(os.getenv("BROKER_PORT", "8883"))
MQTT_USER = os.getenv("MQTT_USER")
MQTT_PASS = os.getenv("MQTT_PASS")
TOPIC = os.getenv("TOPIC", "iot/sensor/dht11")
# ============================================================

CSV_FILE = "sensor_data.csv"
received_count = 0


def init_csv():
    """Skapar CSV-fil med header om den inte redan finns."""
    if not os.path.exists(CSV_FILE):
        with open(CSV_FILE, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["timestamp", "temperature_c", "humidity_pct", "sensor_id"])
        print(f"📄 Skapade {CSV_FILE}")


def on_connect(client, userdata, flags, rc, properties=None):
    if rc == 0:
        print(f"✅ Ansluten till broker! Prenumererar på '{TOPIC}'...")
        client.subscribe(TOPIC, qos=1)
    else:
        print(f"❌ Anslutning misslyckades, kod: {rc}")


def on_message(client, userdata, msg):
    """Kallas varje gång ett meddelande tas emot."""
    global received_count

    try:
        data = json.loads(msg.payload.decode("utf-8"))

        # Spara till CSV
        with open(CSV_FILE, "a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                data["timestamp"],
                data["temperature_c"],
                data["humidity_pct"],
                data["sensor_id"]
            ])

        received_count += 1
        print(f"[{received_count}] 💾 Sparad: {data['temperature_c']}°C | "
              f"{data['humidity_pct']}% | {data['timestamp']}")

    except (json.JSONDecodeError, KeyError) as e:
        print(f"⚠️ Fel vid bearbetning av meddelande: {e}")


def main():
    init_csv()

    client = mqtt.Client(
        client_id="csv_subscriber",
        protocol=mqtt.MQTTv5
    )

    client.tls_set(tls_version=ssl.PROTOCOL_TLS)
    client.username_pw_set(MQTT_USER, MQTT_PASS)
    client.on_connect = on_connect
    client.on_message = on_message

    print(f"Ansluter till {BROKER_URL}:{BROKER_PORT}...")
    client.connect(BROKER_URL, BROKER_PORT)

    print("Väntar på meddelanden... (Ctrl+C för att stoppa)")
    print("-" * 50)

    try:
        client.loop_forever()
    except KeyboardInterrupt:
        print(f"\n{'='*50}")
        print(f"✅ Stoppat. Totalt {received_count} datapunkter sparade i {CSV_FILE}")
        client.disconnect()


if __name__ == "__main__":
    main()
