
import boto3
import json

iot_client = boto3.client("iot-data", region_name="us-east-1")

def handler(event, context):
    # Example: if battery < 20 or temperature > 80, send command to device
    for record in event['Records']:
        message = json.loads(record['body'])  # assuming SQS / EventBridge triggers
        device_id = message["deviceId"]
        temperature = message["temperature"]
        battery = message["battery"]

        if battery < 20:
            command = {"deviceId": device_id, "action": "stop", "processedData": {"battery": battery}}
        elif temperature > 80:
            command = {"deviceId": device_id, "action": "move", "processedData": {"temperature": temperature}}
        else:
            command = {"deviceId": device_id, "processedData": message}

        # Publish back to devices
        iot_client.publish(
            topic="commands/topic",
            qos=1,
            payload=json.dumps(command)
        )
        
        print(f"Sent command/processed telemetry to {device_id}: {command}")
