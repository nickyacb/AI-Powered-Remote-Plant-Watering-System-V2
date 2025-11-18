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
    device_status = check_device_connection()
    
    try:
        # Build conversation context
        context = ""
        if conversation_history:
            context = "\n\nConversation history:\n"
            for msg in conversation_history[-4:]:  # Last 4 messages for context
                role = "You" if msg['role'] == 'assistant' else "User"
                context += f"{role}: {msg['message']}\n"
        
        prompt = f"""You are a plant watering assistant. Keep responses under 30 words.
        
        Current: Moisture {current_moisture}%, Device {device_status}
        
        Rules:
        - For watering requests: ask "Moisture is X%. Activate pump? Say 'yes' to confirm."
        - Only activate after user says "yes"
        - For status requests: report current moisture and device status
        
        Be brief and helpful.{context}
        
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
                    'inferenceConfig': {'max_new_tokens': 100}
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
