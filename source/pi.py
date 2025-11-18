import boto3
import json
import time
import random
import threading
import os
from dotenv import load_dotenv
from awsiot import mqtt_connection_builder
from awscrt import io, mqtt

# Load environment variables
load_dotenv()

# IoT client for publishing sensor data
iot_client = boto3.client('iot-data', region_name='us-east-1')

# MQTT connection setup
event_loop_group = io.EventLoopGroup(1)
host_resolver = io.DefaultHostResolver(event_loop_group)
client_bootstrap = io.ClientBootstrap(event_loop_group, host_resolver)

mqtt_connection = mqtt_connection_builder.mtls_from_path(
    endpoint=os.getenv('IOT_ENDPOINT', 'your-iot-endpoint.iot.us-east-1.amazonaws.com'),
    cert_filepath="certs/device.pem.crt",
    pri_key_filepath="certs/private.pem.key",
    ca_filepath="certs/AmazonRootCA1.pem",
    client_bootstrap=client_bootstrap,
    client_id="raspberry_pi",
    clean_session=False,
    keep_alive_secs=30
)

# Global variables
pump_status = "OFF"
current_moisture = 0

def pump_command_callback(topic, payload, **kwargs):
    global pump_status
    try:
        command_data = json.loads(payload.decode('utf-8'))
        if command_data.get('command') == 'ACTIVATE_PUMP':
            pump_status = "ON"
            print(f"PUMP ACTIVATED. Moisture level: {command_data.get('moisture_level', 'unknown')}%")
            # Simulate pump running for 10 seconds
            threading.Timer(10.0, lambda: set_pump_off()).start()
    except Exception as e:
        print(f"Error processing pump command: {e}")

def set_pump_off():
    global pump_status
    pump_status = "OFF"
    print("Pump OFF")

def publish_sensor_data():
    global current_moisture
    while True:
        # Simulate sensor reading
        current_moisture = random.randint(10, 90)
        
        sensor_data = {
            'moisture': current_moisture,
            'timestamp': int(time.time()),
            'device_id': 'raspberry_pi'
        }

        # Publish sensor data
        iot_client.publish(
            topic='capstone/sensor',
            payload=json.dumps(sensor_data)
        )
        
        # Display status
        print(f"Moisture: {current_moisture}% | Pump: {pump_status}")
        
        time.sleep(10)

# Connect to AWS IoT
print("Connecting to AWS IoT...")
connect_future = mqtt_connection.connect()
connect_future.result()
print("Connected!")

# Subscribe to pump control topic
subscribe_future, packet_id = mqtt_connection.subscribe(
    topic="capstone/pump/control",
    qos=mqtt.QoS.AT_LEAST_ONCE,
    callback=pump_command_callback
)
subscribe_future.result()
print("Subscribed to pump control topic")

try:
    # Start sensor data publishing in main thread
    publish_sensor_data()
except KeyboardInterrupt:
    print("\n🛑 Shutting down...")
    disconnect_future = mqtt_connection.disconnect()
    disconnect_future.result()
    print("Disconnected from AWS IoT")