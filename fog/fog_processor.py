import json
import os
import time
from datetime import datetime, timezone

import pandas as pd
import paho.mqtt.client as mqtt
from google.cloud import bigquery
import ssl

CSV_FILE = "C:/Users/JUASJUAS/Desktop/5to/B/Cloud/Final/edge/sensor_data.csv"
TOPIC = "test/cloud"
SENSORS_EXPECTED = {"s1", "s2", "s3", "s4"}
COOLDOWN_SECONDS = 60

# HiveMQ Cloud: credenciales por variables de entorno (MQTT_HOST, MQTT_USERNAME, MQTT_PASSWORD)
BROKER_HOST = os.environ["MQTT_HOST"]
BROKER_PORT = 8883
BROKER_USERNAME = os.environ["MQTT_USERNAME"]
BROKER_PASSWORD = os.environ["MQTT_PASSWORD"]
CLIENT_ID = "fog-processor"

# BigQuery config (hardcoded per solicitud)
TABLE_FQN = "cloud-albert.iot.sensor_avg"

# Inicializa cliente BigQuery siempre; si falla, se deja en None pero se loguea
try:
    bq = bigquery.Client()
    table_id = TABLE_FQN
    print(f"Fog → BigQuery listo para insertar en {TABLE_FQN}")
except Exception as e:
    bq = None
    table_id = None
    print(f"Fog → error iniciando BigQuery client: {e}")

mqttc = mqtt.Client(client_id=CLIENT_ID)
mqttc.username_pw_set(BROKER_USERNAME, BROKER_PASSWORD)
# TLS required by HiveMQ Cloud
mqttc.tls_set(cert_reqs=ssl.CERT_REQUIRED, tls_version=ssl.PROTOCOL_TLS_CLIENT)
mqttc.connect(BROKER_HOST, BROKER_PORT)

def ensure_mqtt_connected():
    if mqttc.is_connected():
        return
    try:
        mqttc.reconnect()
    except Exception:
        # fallback to fresh connect
        mqttc.connect(BROKER_HOST, BROKER_PORT)


while True:
    try:
        ensure_mqtt_connected()

        df = pd.read_csv(CSV_FILE)
        # Convertir a UTC para comparaciones consistentes
        df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)

        cutoff = pd.Timestamp.utcnow() - pd.Timedelta(minutes=1)
        last = df[df["timestamp"] > cutoff]

        if last.empty:
            print("Fog → sin datos del último minuto; se omite publish")
            time.sleep(COOLDOWN_SECONDS)
            continue

        # Promedios por sensor
        by_sensor = (
            last.groupby("sensor")[["temperature", "humidity"]]
            .mean()
            .rename(columns={"temperature": "avg_temperature", "humidity": "avg_humidity"})
            .reset_index()
        )

        # Asegura presencia de los 4 sensores (rellena con NaN si faltan)
        by_sensor = by_sensor.set_index("sensor").reindex(SENSORS_EXPECTED).reset_index()

        sensor_payload = []
        counts = last.groupby("sensor").size()
        for _, row in by_sensor.iterrows():
            sensor_id = row["sensor"]
            sensor_payload.append(
                {
                    "sensor": sensor_id,
                    "avg_temperature": None if pd.isna(row["avg_temperature"]) else round(row["avg_temperature"], 2),
                    "avg_humidity": None if pd.isna(row["avg_humidity"]) else round(row["avg_humidity"], 2),
                    "count": int(counts.get(sensor_id, 0)),
                }
            )

        payload = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "sensors": sensor_payload,
            "window_seconds": 60,
        }

        mqttc.publish(TOPIC, json.dumps(payload))

        # Inserción en BigQuery siempre que el cliente esté disponible
        if bq and table_id:
            rows = [
                {
                    "sensor": entry["sensor"],
                    "timestamp": payload["timestamp"],
                    "avg_temperature": entry["avg_temperature"],
                    "avg_humidity": entry["avg_humidity"],
                }
                for entry in sensor_payload
            ]
            try:
                errors = bq.insert_rows_json(table_id, rows)
                if errors:
                    print(f"Fog → error al insertar en BigQuery: {errors}")
                else:
                    print(f"Fog → insertado en BigQuery: {len(rows)} filas en {table_id}")
            except Exception as e:
                print("Fog → error al insertar en BigQuery:", e)
        else:
            print("Fog → BigQuery no disponible, se omite inserción")

        print("Fog → publicado MQTT:", payload)
    except Exception as e:
        print("Fog → error en ciclo:", e)

    time.sleep(COOLDOWN_SECONDS)
