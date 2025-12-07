from constructs import Construct
from aws_cdk import aws_sns as sns

class AlertsTopic(Construct):
    def __init__(self, scope: Construct, id: str):
        super().__init__(scope, id)

        self.topic = sns.Topic(self, id)
        ## SNS is used to alert dashboard users of high priority information