import boto3
import json

dynamodb = boto3.resource('dynamodb', region_name='us-east-1')

def lambda_handler(event, context):
    table = dynamodb.Table('SensorData')
    
    # Save sensor data to DynamoDB
    table.put_item(
        Item={
            'device_id': event['device_id'],
            'moisture': event['moisture'],
            'timestamp': event['timestamp']
        }
    )
    
    return {'statusCode': 200}
