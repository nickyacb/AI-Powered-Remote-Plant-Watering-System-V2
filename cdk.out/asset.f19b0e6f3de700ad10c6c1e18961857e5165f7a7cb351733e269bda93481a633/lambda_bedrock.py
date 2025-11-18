import boto3
import json

bedrock = boto3.client('bedrock-runtime', region_name='us-east-1')
iot_client = boto3.client('iot-data', region_name='us-east-1')

def lambda_handler(event, context):
    # Extract message from IoT event
    message = event['message']

    # Call Bedrock
    response = bedrock.invoke_model(
        modelId='amazon.nova-micro-v1:0',
        body=json.dumps({
            'messages': [{'role': 'user', 'content': [{'text': message}]}],
            'inferenceConfig': {'max_new_tokens': 100}
        })
    )

    # Parse response
    result = json.loads(response['body'].read())
    bedrock_response = result['output']['message']['content'][0]['text']

    iot_client.publish(
        topic='capstone/bedrock/output',
        payload=json.dumps({'message': bedrock_response})
    )

    return {'statusCode': 200, 'body': bedrock_response}