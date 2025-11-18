import boto3
import json

iot_client = boto3.client('iot-data', region_name='us-east-1')

def lambda_handler(event, context):
    moisture = event['moisture']
    device_id = event.get('device_id', 'unknown')

    pump_command = {
        'command': 'ACTIVATE_PUMP',
        'moisture_level': moisture,
        'timestamp': event.get('timestamp')
    }

    iot_client.publish(
        topic='capstone/pump/control',
        payload=json.dumps(pump_command)
    )

    print(f"Pump activated for device {device_id}, moisture: {moisture}%")
    
    return {
        'statusCode': 200,
        'body': f'Pump activation sent for moisture level {moisture}%'
    }