from aws_cdk import (
    # Duration,
    Stack,
    aws_apigateway,
    aws_cognito,
    aws_iam,
    aws_events,
    aws_iot,
    CfnOutput,
    aws_lambda
    # aws_sqs as sqs,
)

import boto3.session
from constructs import Construct
import os
from resources.dynamo_telemetry_table import TelemetryTable
from resources.lambda_processor import ProcessorLambda
from resources.s3_archive_bucket import RawArchiveBucket
from resources.sns_alerts_topic import AlertsTopic
import boto3
from typing import List
import json

project_root = os.path.dirname(os.path.dirname(__file__))  # go up from iot_smart_fleet/

class IotSmartFleetStack(Stack):

    table = None
    bucket = None
    topic = None
    lambda_fns = None

    def set_api_gateway(self):

        command_processor = ProcessorLambda(self, "command").function
        command_processor.add_environment("TOPIC_COMMANDS", "commands/topic")

        command_processor.add_to_role_policy(aws_iam.PolicyStatement(
            actions=["iot:Publish"],
            resources=["*"] 
        ))

        api = aws_apigateway.LambdaRestApi(
            self, "CommandApi",
            handler=command_processor,
            proxy=False
        )

        user_pool = aws_cognito.UserPool(self, "SmartFleetUsers",
            self_sign_up_enabled=True,
            sign_in_aliases=aws_cognito.SignInAliases(email=True)
        )

        # Create a user pool client (for API auth)
        # Enable USER_PASSWORD_AUTH flow for username/password authentication
        user_pool_client = aws_cognito.UserPoolClient(self, "SmartFleetClient",
            user_pool=user_pool,
            auth_flows=aws_cognito.AuthFlow(
                user_password=True, 
                user_srp=True        
            ),
            generate_secret=False    
        )

        # Protect API Gateway method
        commands = api.root.add_resource("send-command")
        commands.add_method(
            "POST",
            aws_apigateway.LambdaIntegration(command_processor),
            authorization_type=aws_apigateway.AuthorizationType.COGNITO,
            authorizer=aws_apigateway.CognitoUserPoolsAuthorizer(
                self, "CognitoAuthorizer",
                cognito_user_pools=[user_pool]
            )
        )

        CfnOutput(self, "ApiUrl", value=api.url)
        CfnOutput(self, "UserPoolId", value=user_pool.user_pool_id)
        CfnOutput(self, "UserPoolClientId", value=user_pool_client.user_pool_client_id)
        


    def set_iot_endpoint(self):
   
        client = boto3.client("iot")
        endpoint = client.describe_endpoint(endpointType="iot:Data-ATS")["endpointAddress"]

        config_dir = os.path.join(project_root, "simulator")
        os.makedirs(config_dir, exist_ok=True)
        config_file = os.path.join(config_dir, "config.json")

        with open(config_file, "w") as f:
            json.dump({"AWS_IOT_ENDPOINT": endpoint}, f)

    def set_event_bus(self):

        bus = aws_events.CfnEventBus(self, "EventBus", name="Bus")

        forward_processor = ProcessorLambda(self, "forwarder").function

        bus_arn = f"arn:aws:events:{self.region}:{self.account}:event-bus/Bus"
        forward_processor.add_to_role_policy(
            aws_iam.PolicyStatement(
                actions=["events:PutEvents"],  # Allow Lambda to send events to EventBridge
                resources=[bus_arn] 
            )
        )

        # Policy to event bus to allow Lambda role to put events
        aws_events.CfnEventBusPolicy(
            self,
            "EventBusPolicy",
            event_bus_name=bus.name,
            statement_id="AllowLambdaToPutEvents",
            statement={
                "Effect": "Allow",
                "Principal": {
                    "AWS": forward_processor.role.role_arn
                },
                "Action": "events:PutEvents",
                "Resource": bus_arn
            }
        )

        # IoT Topic Rule to trigger the Lambda function
        iot_topic_rule = aws_iot.CfnTopicRule(
            self,
            "IoTToEventBridgeRule",
            topic_rule_payload=aws_iot.CfnTopicRule.TopicRulePayloadProperty(
                sql='SELECT * FROM "telemetry/topic"',  # SQL for matching messages
                actions=[{
                    "lambda": {
                        "functionArn": forward_processor.function_arn,
                    }
                }],
                rule_disabled=False  # Enable the IoT Rule
            )
        )

        # Allow IoT Core to invoke the Lambda function
        aws_lambda.CfnPermission(
            self,
            "AllowIoTInvokeLambda",
            action="lambda:InvokeFunction",
            function_name=forward_processor.function_name,
            principal="iot.amazonaws.com"
        )

        # 5EventBridge Rules for processing different events
        rules = [
            ("TelemetryRule", self.lambda_fns['telemetry'], {
                "source": ["iot.telemetry"], 
                "detail-type": ["IoT Telemetry Data"]
            }),
            ("AlertRule", self.lambda_fns['alert'], {
                "source": ["iot.telemetry"],
                "detail-type": ["IoT Telemetry Data"],
                "detail": {
                    "temperature": [{"numeric": [">", 80]}],
                    "battery": [{"numeric": ["<", 20]}]
                }
            }),
            ("MaintenanceRule", self.lambda_fns['maintenance'], {
                "source": ["iot.telemetry"],
                "detail-type": ["IoT Telemetry Data"],
                "detail": {
                    "speed": [{"numeric": [">", 120]}],
                    "fault_code": [{"exists": True}]
                }
            }),
        ]

        # Rules for each pattern (target each respective lambda function) and grant permission for Lambda to be invoked
        for rule_name, target_fn, pattern in rules:
            event_rule = aws_events.CfnRule(
                self,
                rule_name,
                name=rule_name,
                event_bus_name=bus.name,
                event_pattern=pattern,
                targets=[{
                    "arn": target_fn.function_arn,
                    "id": f"{rule_name}Target"
                }]
            )

            rule_arn = f"arn:aws:events:{self.region}:{self.account}:rule/{bus.name}/{rule_name}"
            target_fn.add_permission(
                f"AllowEventBridgeInvoke{target_fn.node.id}",
                principal=aws_iam.ServicePrincipal("events.amazonaws.com"),
                action="lambda:InvokeFunction",
                source_arn=rule_arn
            )
 
    def set_event_lambda_handlers(self, function_names : List[str]):

        lambdas = {}

        for function_name in function_names:

            processor = ProcessorLambda(self, function_name).function

            ## Add objects into the lambda function environment
            processor.add_environment("TABLE_NAME", self.table.table_name)
            processor.add_environment("BUCKET", self.bucket.bucket_name)
            processor.add_environment("ALERT_TOPIC_ARN", self.topic.topic_arn)

            ## Grant access for lambda function to manipulate objects
            self.table.grant_write_data(processor)
            self.bucket.grant_put(processor)
            self.topic.grant_publish(processor)

            lambdas[function_name] = processor
             
        return lambdas

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:

        super().__init__(scope, construct_id, **kwargs)

        ## Dynamically set iot endpoint to the simulator config.json to connect OT w/ IT
        self.set_iot_endpoint()

        # Create individual constructs
        self.table = TelemetryTable(self, "TelemetryDB").table
        self.bucket = RawArchiveBucket(self, "ArchiveBucket").bucket
        self.topic = AlertsTopic(self, "AlertsTopic").topic

        # Create Lambda Functions 
        lambda_names = ['telemetry', 'alert', 'maintenance']
        self.lambda_fns = self.set_event_lambda_handlers(lambda_names)

        ## Set up IOT Core --> Event Bridge --> Lambda Funnel
        self.set_event_bus()
        self.set_api_gateway()

        