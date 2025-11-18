import boto3
import json

bedrock = boto3.client('bedrock-runtime', region_name='us-east-1')
iot_client = boto3.client('iot-data', region_name='us-east-1')
dynamodb = boto3.resource('dynamodb', region_name='us-east-1')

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

def lambda_handler(event, context):
    message = event['message']

    sensor_data = get_latest_sensor_data()
    current_moisture = sensor_data['moisture'] if sensor_data else "unavailable"
    
    # prompt
    prompt = f"""You are a home assistant AI for a remote plant watering system. 
    Your main function is to help monitor and manage plant care.
    
    Current sensor data: Soil moisture is {current_moisture}%
    
    When users ask about plant conditions, soil status, watering needs, or anything related to plant health, 
    always reference the current moisture reading and provide appropriate advice.
    
    Examples of requests that need sensor data:
    - "How is my plant doing?"
    - "Does my plant need water?"
    - "What's the soil condition?"
    - "Should I water the plant?"
    - "Is the plant healthy?"
    
    Provide helpful, conversational responses about plant care."""
    
    # # Check if user is asking about soil moisture
    # if 'moisture' in message.lower() or 'soil' in message.lower():
    #     sensor_data = get_latest_sensor_data()
    #     if sensor_data:
    #         moisture = sensor_data['moisture']
    #         message += f" Current soil moisture is {moisture}%."
    
    # Call Bedrock 
    response = bedrock.invoke_model(
        modelId='amazon.nova-micro-v1:0',
        body=json.dumps({
            'messages': [
                {'role': 'system', 'content': [{'text': prompt}]},
                {'role': 'user', 'content': [{'text': message}]}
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
