from constructs import Construct
from aws_cdk import aws_lambda


class ProcessorLambda(Construct):
    def __init__(self, scope: Construct, id: str):
        super().__init__(scope, id)

        # Create lambda to manipulate other constrctus
        self.function = aws_lambda.Function(
            self, f"{id.capitalize()}Lambda",
            runtime=aws_lambda.Runtime.PYTHON_3_11,
            handler=f"{id}.handler",
            code=aws_lambda.Code.from_asset(f"lambda/processor"),
        )