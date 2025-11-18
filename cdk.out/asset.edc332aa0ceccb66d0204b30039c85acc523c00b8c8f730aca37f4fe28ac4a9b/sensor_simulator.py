import boto3
import json
import time
import random

iot_client = boto3.client('iot-data', region_name='us-east-1')

while True:
    moisture_level = random.randint(10, 90)
    
    sensor_data = {
        'moisture': moisture_level,
        'timestamp': int(time.time()),
        'device_id': 'raspberry_pi'
    }

    iot_client.publish(
        topic='capstone/sensor',
        payload=json.dumps(sensor_data)
    )
    
    print(f"Published: Moisture {moisture_level}%")
    
    time.sleep(10)