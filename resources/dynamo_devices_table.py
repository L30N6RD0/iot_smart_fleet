from aws_cdk import aws_dynamodb as dynamodb

class DevicesTable(Stack):
    def __init__(self, scope, id, **kwargs):
        super().__init__(scope, id, **kwargs)

        self.table = dynamodb.Table(self, id,
            partition_key=dynamodb.Attribute(name="device_id", type=dynamodb.AttributeType.STRING),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST
        )
