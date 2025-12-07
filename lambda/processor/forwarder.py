import json
import boto3
import base64

events = boto3.client('events')

def handler(event, context):
    # Decode IoT payload if needed
    if 'payload' in event:
        payload_json = json.loads(base64.b64decode(event['payload']).decode('utf-8'))
    else:
        payload_json = event

    events.put_events(
        Entries=[{
            'Source': 'iot.telemetry',
            'DetailType': 'IoT Telemetry Data',
            'Detail': json.dumps(payload_json),
            'EventBusName': 'Bus'
        }]
    )
    return {"status": "ok"}