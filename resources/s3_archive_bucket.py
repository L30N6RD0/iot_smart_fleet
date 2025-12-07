from constructs import Construct
from aws_cdk import aws_s3 as s3

class RawArchiveBucket(Construct):
    def __init__(self, scope: Construct, id: str):
        super().__init__(scope, id)

        self.bucket = s3.Bucket(self, id)
        ## S3 is good for archiving telemtry data from the past;
        ## DynamoDB turns expensive fast for long term storage of non pressue fast queries