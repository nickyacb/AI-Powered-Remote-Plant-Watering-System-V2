import boto3
import json
import threading
import time
import os
from dotenv import load_dotenv
from awsiot import mqtt_connection_builder
from awscrt import io, mqtt

# Load environment variables
load_dotenv()

# Create IoT client
iot_client = boto3.client('iot-data', region_name='us-east-1')

# Event loop group and host resolver
event_loop_group = io.EventLoopGroup(1)
host_resolver = io.DefaultHostResolver(event_loop_group)
client_bootstrap = io.ClientBootstrap(event_loop_group, host_resolver)

# Build MQTT connection
mqtt_connection = mqtt_connection_builder.mtls_from_path(
    endpoint=os.getenv('IOT_ENDPOINT', 'your-iot-endpoint.iot.us-east-1.amazonaws.com'),
    cert_filepath="certs/device.pem.crt",
    pri_key_filepath="certs/private.pem.key",
    ca_filepath="certs/AmazonRootCA1.pem",
    client_bootstrap=client_bootstrap,
    client_id="windows",
    clean_session=False,
    keep_alive_secs=30
)

response_received = threading.Event()
bedrock_response = None
conversation_history = []

def message_callback(topic, payload, **kwargs):
    global bedrock_response, conversation_history
    payload_data = json.loads(payload.decode('utf-8'))
    bedrock_response = payload_data['message']
    conversation_history = payload_data.get('conversation_history', [])
    response_received.set()

# Connect to AWS IoT
connect_future = mqtt_connection.connect()
connect_future.result()

# Subscribe to topic
subscribe_future, packet_id = mqtt_connection.subscribe(
    topic="capstone/bedrock/output",
    qos=mqtt.QoS.AT_LEAST_ONCE,
    callback=message_callback
)
subscribe_future.result()

while True:
    # Get user input
    message = input("> ")

    # Publish message to IoT topic with conversation history
    iot_client.publish(
        topic='capstone/bedrock/input',
        payload=json.dumps({
            'message': message,
            'conversation_history': conversation_history
        })
    )

    # Check if user wants to exit
    if message.lower() == 'q':
        break

    if response_received.wait(timeout=10):
        print(f"Bedrock: {bedrock_response}")
        response_received.clear()
    else:
        print("No response received")

# Disconnect
disconnect_future = mqtt_connection.disconnect()
disconnect_future.result()
