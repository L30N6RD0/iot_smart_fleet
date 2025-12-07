import json
import boto3
import os

iot_client = boto3.client("iot-data")
TOPIC = os.environ["TOPIC_COMMANDS"]

def handler(event, context):
    # event['body'] is the POST body
    body = json.loads(event.get("body", "{}"))

    # Must contain deviceId and action
    device_id = body.get("device_id")
    action = body.get("action")

    if not device_id or not action:
        return {"statusCode": 400, "body": "Missing device_id or action"}

    # Publish to IoT Core
    iot_client.publish(
        topic=TOPIC,
        qos=1,
        payload=json.dumps({"device_id": device_id, "action": action})
    )

    return {"statusCode": 200, "body": f"Command sent to {device_id}"}
