from aws_cdk import (
    # Duration,
    Stack,
    # aws_sqs as sqs,
    aws_lambda as _lambda,
    aws_iam as iam,
    aws_dynamodb as dynamodb,
)
from constructs import Construct

class RemoteWaterPlantStack(Stack):

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # The code that defines your stack goes here

        # DynamoDB table
        sensor_table = dynamodb.Table(
            self, "SensorData",
            partition_key=dynamodb.Attribute(name="device_id", type=dynamodb.AttributeType.STRING),
            sort_key=dynamodb.Attribute(name="timestamp", type=dynamodb.AttributeType.NUMBER),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST
        )

        bedrock_lambda = _lambda.Function(
            self, "BedrockLambda",
            runtime=_lambda.Runtime.PYTHON_3_9,
            handler="lambda_bedrock.lambda_handler",
            code=_lambda.Code.from_asset("source"),
            environment={
                "TABLE_NAME": sensor_table.table_name
            }
        )

        bedrock_lambda.add_to_role_policy(
            iam.PolicyStatement(
                actions=["bedrock:InvokeModel"],
                resources=["*"]
            )
        )

        bedrock_lambda.add_to_role_policy(
            iam.PolicyStatement(
                actions=["iot:Publish"],
                resources=["*"]
            )
        )





        # Add DynamoDB permissions to bedrock lambda
        bedrock_lambda.add_to_role_policy(
            iam.PolicyStatement(
                actions=["dynamodb:Scan", "dynamodb:GetItem"],
                resources=[sensor_table.table_arn]
            )
        )

        # Sensor data handler Lambda
        sensor_lambda = _lambda.Function(
            self, "SensorDataHandler",
            runtime=_lambda.Runtime.PYTHON_3_9,
            handler="lambda_sensor_data_to_dynamo.lambda_handler",
            code=_lambda.Code.from_asset("source"),
        )

        # Add DynamoDB permissions
        sensor_lambda.add_to_role_policy(
            iam.PolicyStatement(
                actions=["dynamodb:PutItem"],
                resources=[sensor_table.table_arn]
            )
        )

        bedrock_lambda.add_to_role_policy(
            iam.PolicyStatement(
                actions=["dynamodb:Query", "dynamodb:Scan", "dynamodb:GetItem"],
                resources=[sensor_table.table_arn]
            )
        )



