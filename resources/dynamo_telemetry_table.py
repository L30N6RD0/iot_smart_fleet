from constructs import Construct
from aws_cdk import aws_dynamodb as dynamodb

class TelemetryTable(Construct):
    def __init__(self, scope: Construct, id: str):
        super().__init__(scope, id)

        self.table = dynamodb.Table(
            self, id,
            partition_key={"name": "device_id", "type": dynamodb.AttributeType.STRING}, ## this is going to be the device ID
            sort_key={"name": "created_at", "type": dynamodb.AttributeType.NUMBER}, ## this is going to be the timestamp of creation of telemetry data
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST
        )

        ## OTHER USEFUL ATTRIBUTES FOR DYNAMODB: 
        ## 1) TTL
        ## 2) Regular attributes declaration

