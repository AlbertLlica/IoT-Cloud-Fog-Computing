import csv
import time
import random
from datetime import datetime
import pytz

CSV_FILE = "sensor_data.csv"
SENSORS = ["s1", "s2", "s3", "s4"]

LIMA_TZ = pytz.timezone('America/Lima')

with open(CSV_FILE, "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["timestamp", "sensor", "temperature", "humidity"])

while True:
    now_utc = datetime.utcnow().replace(tzinfo=pytz.utc)  # hora UTC
    now_lima = now_utc.astimezone(LIMA_TZ).replace(microsecond=0)  # convertir a Lima y eliminar microsegundos
    
    timestamp = now_lima.isoformat()
    with open(CSV_FILE, "a", newline="") as f:
        writer = csv.writer(f)
        for s in SENSORS:
            writer.writerow([
                timestamp,
                s,
                round(random.uniform(18, 35), 2),
                round(random.uniform(40, 80), 2)
            ])
    
    print("Edge → datos escritos")
    
    time.sleep(25)
