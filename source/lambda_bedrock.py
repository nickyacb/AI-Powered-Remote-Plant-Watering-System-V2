import boto3
import json
import os
import time
from datetime import datetime

bedrock = boto3.client('bedrock-runtime', region_name='us-east-1')
iot_client = boto3.client('iot-data', region_name='us-east-1')
dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
lambda_client = boto3.client('lambda', region_name='us-east-1')
iot_shadow_client = boto3.client('iot-data', region_name='us-east-1')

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

def get_device_status_with_time():
    try:
        sensor_data = get_latest_sensor_data()
        if sensor_data:
            last_reading = int(sensor_data['timestamp'])
            current_time = int(time.time())
            time_diff = current_time - last_reading
            
            # Format last active time
            last_active = datetime.fromtimestamp(last_reading).strftime('%m/%d/%Y at %H:%M:%S')
            
            if time_diff < 60:  # Less than 1 minute
                return "online", f"currently active (last reading: {last_active})"
            else:
                return "offline", f"last active on {last_active}"
        return "unknown", "no data available"
    except Exception as e:
        print(f"Error checking connection: {e}")
        return "unknown", "status unavailable"

def get_shadow_data():
    try:
        response = iot_shadow_client.get_thing_shadow(thingName='raspberry_pi')
        shadow = json.loads(response['payload'].read())
        return shadow.get('state', {}).get('reported', {})
    except Exception as e:
        print(f"Error getting shadow: {e}")
        return None

def get_sensor_data_with_fallback():
    # Try live data first
    live_data = get_latest_sensor_data()
    if live_data:
        return live_data, "live"
    
    # Fallback to shadow data
    shadow_data = get_shadow_data()
    if shadow_data and 'moisture' in shadow_data:
        return shadow_data, "shadow"
    
    return None, "unavailable"

def lambda_handler(event, context):
    # Extract message and conversation history from IoT event
    if isinstance(event, str):
        message = event
        conversation_history = []
    elif 'message' in event:
        message = event['message']
        conversation_history = event.get('conversation_history', [])
    else:
        message = str(event)
        conversation_history = []
    
    print(f"Processing message: {message}")
    
    sensor_data = get_latest_sensor_data()
    current_moisture = sensor_data['moisture'] if sensor_data else "unavailable"
    device_status, status_detail = get_device_status_with_time()
    
    try:
        # Build conversation context
        context = ""
        if conversation_history:
            context = "\n\nConversation history:\n"
            for msg in conversation_history[-4:]:  # Last 4 messages for context
                role = "You" if msg['role'] == 'assistant' else "User"
                context += f"{role}: {msg['message']}\n"
        
        prompt = f"""You are a friendly plant care assistant. Be conversational and natural, but keep responses concise (1-2 sentences max).
        
        Current status: Moisture {current_moisture}%, Device {device_status}
        Device details: {status_detail}
        
        Guidelines:
        - For watering requests: "Your plant's moisture is X%. Want me to activate the pump? Just say 'yes' to confirm."
        - For status/connection requests: Include the detailed timestamp information from device details
        - Only activate pump after user confirms with "yes"
        - Be helpful and personable, but don't ramble
        - Use natural language, not robotic responses
        
        Respond like you're chatting with a friend about their plant.{context}
        
        User: "{message}"""
        
        # Check if user is confirming pump activation
        if message.lower().strip() == 'yes' and sensor_data:
            try:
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
                    'messages': [{
                        'role': 'user',
                        'content': [{'text': prompt}]
                    }],
                    'inferenceConfig': {'max_new_tokens': 75}
                })
            )
            result = json.loads(response['body'].read())
            bedrock_response = result['output']['message']['content'][0]['text']
        
        # Update conversation history
        conversation_history.append({'role': 'user', 'message': message})
        conversation_history.append({'role': 'assistant', 'message': bedrock_response})
        
        # Keep only last 10 messages
        conversation_history = conversation_history[-10:]
        
        # Publish response with conversation history
        iot_client.publish(
            topic='capstone/bedrock/output',
            payload=json.dumps({
                'message': bedrock_response,
                'conversation_history': conversation_history
            })
        )
        
        return {
            'statusCode': 200,
            'body': json.dumps({
                'message': bedrock_response,
                'conversation_history': conversation_history
            })
        }
        
    except Exception as e:
        print(f"Error: {str(e)}")
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }
