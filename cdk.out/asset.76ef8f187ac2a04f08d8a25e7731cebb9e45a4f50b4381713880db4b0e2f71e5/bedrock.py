import boto3
import json
import threading
import time
from AWSIoTPythonSDK.MQTTLib import AWSIoTMQTTClient

# Create IoT client
iot_client = boto3.client('iot-data', region_name='us-east-1')

mqtt_client = AWSIoTMQTTClient("windows")
mqtt_client.configureEndpoint("a1z8goyclzhaq8-ats.iot.us-east-1.amazonaws.com", 8883)
mqtt_client.configureCredentials("certs/AmazonRootCA1.pem", "certs/private.pem.key", "certs/device.pem.crt")

response_received = threading.Event()
bedrock_response = None

def message_callback(client, userdata, message):
    global bedrock_response
    payload = json.loads(message.payload.decode('utf-8'))
    bedrock_response = payload['message']
    response_received.set()

mqtt_client.connect()
mqtt_client.subscribe("capstone/bedrock/output", 1, message_callback)

while True:
    # Get user input
    message = input("> ")

    # Publish message to IoT topic
    iot_client.publish(
        topic='capstone/bedrock/input',
        payload=json.dumps({'message': message})
    )

    # Check if user wants to exit
    if message.lower() == 'q':
        break

    if response_received.wait(timeout=10):
        print(f"Bedrock: {bedrock_response}")
        response_received.clear()
    else:
        print("No response received")

mqtt_client.disconnect()

