import boto3
import json

# Create IoT client
iot_client = boto3.client('iot-data', region_name='us-east-1')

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


