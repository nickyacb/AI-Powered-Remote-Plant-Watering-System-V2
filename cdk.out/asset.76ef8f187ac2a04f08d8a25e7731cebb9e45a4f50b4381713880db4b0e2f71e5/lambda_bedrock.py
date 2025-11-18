import boto3
import json
import os
import time

bedrock = boto3.client('bedrock-runtime', region_name='us-east-1')
iot_client = boto3.client('iot-data', region_name='us-east-1')
dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
lambda_client = boto3.client('lambda', region_name='us-east-1')

def get_latest_sensor_data():
    try:
        table_name = os.environ['TABLE_NAME']
        table = dynamodb.Table(table_name)
        response = table.query(
            KeyConditionExpression='device_id = :device_id',
            ExpressionAttributeValues={':device_id': 'raspberry_pi'},
            ScanIndexForward=False,  
            Limit=1
        )
        if response['Items']:
            return response['Items'][0]
    except Exception as e:
        print(f"Error: {e}")
    return None

def check_device_connection():
    try:
        # Check last sensor reading timestamp
        sensor_data = get_latest_sensor_data()
        if sensor_data:
            last_reading = int(sensor_data['timestamp'])
            current_time = int(time.time())
            time_diff = current_time - last_reading
            
            if time_diff < 60:  
                return "online"
            elif time_diff < 300:  
                return "recently active"
            else:
                return "offline"
        return "no data available"
    except Exception as e:
        print(f"Error checking connection: {e}")
        return "unknown"

def check_device_connection():
    try:
        # Check last sensor reading timestamp
        sensor_data = get_latest_sensor_data()
        if sensor_data:
            last_reading = int(sensor_data['timestamp'])
            current_time = int(time.time())
            time_diff = current_time - last_reading
            
            if time_diff < 60:  # Less than 1 minute ago
                return "online"
            elif time_diff < 300:  # Less than 5 minutes ago
                return "recently active"
            else:
                return "offline"
        return "no data available"
    except Exception as e:
        print(f"Error checking connection: {e}")
        return "unknown"

def lambda_handler(event, context):
    message = event['message']
    sensor_data = get_latest_sensor_data()
    current_moisture = sensor_data['moisture'] if sensor_data else "unavailable"
    device_status = check_device_connection()
    
    prompt = f"""You are a home assistant AI for a remote plant watering system. 
    Your main function is to help monitor and manage plant care.
    
    Current sensor data: Soil moisture is {current_moisture}%
    Device connection status: {device_status}
    
    CAPABILITIES:
    1. Monitor soil moisture levels
    2. Activate water pump when requested by user
    3. Check device connection status
    
    PUMP ACTIVATION RULES:
    - When user requests watering (e.g., "water the plant", "turn on pump", "activate watering"), ask for confirmation first
    - Say: "Current moisture is X%. Do you want me to activate the pump? Reply 'yes' to confirm."
    - Only activate pump after user confirms with "yes"
    - If moisture is above 70%, warn that soil might be too wet
    
    CONNECTION STATUS RULES:
    - When user asks about device status, connection, or if device is working (e.g., "is my device online?", "is the system working?", "device status"), provide the current connection status
    - Connection status can be: online, recently active, offline, or unknown
    
    Examples of pump requests: "water my plant", "turn on the pump", "start watering", "activate irrigation"
    Examples of status requests: "is my device connected?", "device status", "is the system online?", "how is my device?"
    
    Provide helpful, conversational responses about plant care."""
    
    # Check if user is confirming pump activation
    if message.lower().strip() == 'yes' and sensor_data:
        try:
            # Publish pump command to capstone/pump/control
            pump_command = {
                'command': 'ACTIVATE_PUMP',
                'moisture_level': int(sensor_data['moisture']),
                'timestamp': int(sensor_data['timestamp'])
            }
            
            iot_client.publish(
                topic='capstone/pump/control',
                payload=json.dumps(pump_command)
            )
            bedrock_response = f"Pump activated! Watering your plant now. Current moisture: {current_moisture}%"
        except Exception as e:
            bedrock_response = f"Sorry, I couldn't activate the pump. Error: {str(e)}"
    else:
        # Regular Bedrock response
        response = bedrock.invoke_model(
            modelId='amazon.nova-micro-v1:0',
            body=json.dumps({
                'messages': [
                    {'role': 'user', 'content': [{'text': f"{prompt}\n\nUser question: {message}"}]}
                ],
                'inferenceConfig': {'max_new_tokens': 150}
            })
        )
        result = json.loads(response['body'].read())
        bedrock_response = result['output']['message']['content'][0]['text']

    iot_client.publish(
        topic='capstone/bedrock/output',
        payload=json.dumps({'message': bedrock_response})
    )

    return {'statusCode': 200, 'body': bedrock_response}
