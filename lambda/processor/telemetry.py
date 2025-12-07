import boto3, os, time, json, math
from decimal import Decimal
from botocore.exceptions import ClientError

dynamodb = boto3.resource("dynamodb")
s3 = boto3.resource("s3")
sns = boto3.resource("sns")

TABLE = os.environ['TABLE_NAME']
BUCKET = os.environ['BUCKET']
TOPIC = os.environ['ALERT_TOPIC_ARN']

def handler(event, context):
    
    detail = event.get('detail', event)
    
    # Handle case where detail might be a JSON string (from EventBridge)
    if isinstance(detail, str):
        detail = json.loads(detail)

    device_id = detail['device_id']
    timestamp = int(detail.get('created_at', time.time()))
    temperature = float(str(detail['temperature']))

    ## ADDING TELEMETRY DATA TO DYNAMO DB
    print(f"Attempting to insert into table: {TABLE}")
    table = dynamodb.Table(TABLE)
    
    item = {
        'device_id': device_id,
        'created_at': timestamp,
        'temperature': Decimal(str(temperature)),  # DynamoDB requires Decimal, not float
        'raw': json.dumps(detail),
    }
    print(f"Item to insert: {json.dumps({k: str(v) for k, v in item.items()}, default=str)}")
    
    try:
        # Put item - DynamoDB composite key (device_id + created_at) naturally ensures uniqueness
        # If the same event is processed twice with same timestamp, it will overwrite (idempotent)
        response = table.put_item(Item=item)
        print(f"PutItem response: {response}")
        print(f"Successfully inserted telemetry for device {device_id} at {timestamp}")
                    
    except ClientError as e:
        error_code = e.response.get('Error', {}).get('Code', 'Unknown')
        error_message = e.response.get('Error', {}).get('Message', str(e))
        print(f"❌ Error inserting into DynamoDB - Code: {error_code}, Message: {error_message}")
        print(f"Full error response: {e.response}")
        raise
    except Exception as e:
        print(f"❌ Unexpected error: {type(e).__name__}: {e}")
        raise

    ## ADDING RAW DATA TO THE S3 BUCKET
    key = f"{device_id}/{timestamp}.json"
    s3.Bucket(BUCKET).put_object(Key=key, Body=json.dumps(detail))

    ## ALERT THROUGH SNS IF NECESSARY
    if temperature is not None and temperature > 70:
        sns.Topic(TOPIC).publish(Message=f"High temp {temperature} on {device_id}", Subject="Alert")

    return {"status": "ok"}