"""
sensor_simulator.py
Simulerar en DHT11 temperatur- och luftfuktighetssensor.
Publicerar data till HiveMQ Cloud via MQTT.

Hur den simulerade lösningen motsvarar en verklig IoT-enhet:
- En riktig DHT11 kopplad till en Raspberry Pi Pico W läser av temperatur (0-50°C)
  och luftfuktighet (20-90%) via en GPIO-pin.
- Pico W kör MicroPython och skickar avläsningar via WiFi till en MQTT-broker.
- Vårt script ersätter hårdvaran: vi genererar realistiska sensorvärden med naturlig
  variation (sinusvåg för dygnscykel + slumpmässigt brus), precis som en riktig sensor
  skulle producera i ett rum under ett dygn.
- Datapaketet (JSON med timestamp, temperatur, luftfuktighet) är identiskt med vad
  en riktig Pico W skulle skicka.
"""

import json
import time
import math
import random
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

# Simuleringsparametrar
INTERVAL_SECONDS = 0.05     # Snabb simulering
NUM_READINGS = 200          # Antal avläsningar att generera
BASE_TEMP = 22.0            # Bastemperatur (°C)
TEMP_AMPLITUDE = 5.0        # Variation (simulerar dygnscykel)
BASE_HUMIDITY = 55.0        # Basluftfuktighet (%)
HUMIDITY_AMPLITUDE = 15.0   # Variation


def simulate_dht11_reading(reading_index: int) -> dict:
    """
    Genererar en realistisk DHT11-avläsning.
    - Temperatur följer en sinuskurva (dygnscykel) + brus.
    - Luftfuktighet är inverterat korrelerad med temperatur (realistiskt).
    - Ibland injiceras en anomali (t.ex. fönster öppnas).
    """
    # Tidsfaktor: simulera 24h-cykel över alla avläsningar
    t = (reading_index / NUM_READINGS) * 2 * math.pi

    # Temperatur med dygnscykel + slumpmässigt brus
    temp = BASE_TEMP + TEMP_AMPLITUDE * math.sin(t) + random.gauss(0, 0.5)

    # Luftfuktighet: inverterad korrelation med temperatur
    humidity = BASE_HUMIDITY - HUMIDITY_AMPLITUDE * math.sin(t) + random.gauss(0, 2.0)

    # Injicera anomalier (~5% av avläsningarna)
    if random.random() < 0.05:
        temp += random.choice([-8, 10])       # Plötslig temperaturändring
        humidity += random.choice([20, -15])   # Fuktighetspik

    # Begränsa till DHT11:s verkliga intervall
    temp = round(max(0, min(50, temp)), 1)
    humidity = round(max(20, min(90, humidity)), 1)

    return {
        "timestamp": datetime.now().isoformat(),
        "temperature_c": temp,
        "humidity_pct": humidity,
        "sensor_id": "sim-dht11-001"
    }


def on_connect(client, userdata, flags, rc, properties=None):
    if rc == 0:
        print("✅ Ansluten till HiveMQ broker!")
    else:
        print(f"❌ Anslutning misslyckades, kod: {rc}")


def main():
    # Skapa MQTT-klient
    client = mqtt.Client(
        client_id="sensor_simulator",
        protocol=mqtt.MQTTv5
    )

    # TLS för HiveMQ Cloud
    client.tls_set(tls_version=ssl.PROTOCOL_TLS)
    client.username_pw_set(MQTT_USER, MQTT_PASS)
    client.on_connect = on_connect

    print(f"Ansluter till {BROKER_URL}:{BROKER_PORT}...")
    client.connect(BROKER_URL, BROKER_PORT)
    client.loop_start()

    # Vänta på anslutning
    time.sleep(2)

    print(f"Börjar skicka {NUM_READINGS} avläsningar till topic '{TOPIC}'...")
    print("-" * 50)

    for i in range(NUM_READINGS):
        reading = simulate_dht11_reading(i)
        payload = json.dumps(reading)

        client.publish(TOPIC, payload, qos=1)

        print(f"[{i+1}/{NUM_READINGS}] Temp: {reading['temperature_c']}°C | "
              f"Fukt: {reading['humidity_pct']}% | "
              f"Tid: {reading['timestamp']}")

        time.sleep(INTERVAL_SECONDS)

    print("-" * 50)
    print("✅ Simulering klar!")
    client.loop_stop()
    client.disconnect()


if __name__ == "__main__":
    main()
