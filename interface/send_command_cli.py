import json
import boto3
import requests
import getpass
from datetime import datetime

# -------------------------------
# Load CDK config
# -------------------------------
with open("interface/config.json") as f:
    config = json.load(f)

API_GATEWAY_URL = config["API_GATEWAY_URL"]           # e.g. https://xxxx.execute-api.region.amazonaws.com/prod/send-command
COGNITO_CLIENT_ID = config["COGNITO_USER_POOL_CLIENT_ID"]
REGION = config["REGION"]
TELEMETRY_TABLE_NAME = config.get("TELEMETRY_TABLE")  # optional DynamoDB table with telemetry
DEVICES_TABLE_NAME = config.get("DEVICES_TABLE")      # optional DynamoDB table with devices

# -------------------------------
# Cognito Functions
# -------------------------------
def cognito_sign_up(username, password, email):
    client = boto3.client("cognito-idp", region_name=REGION)
    try:
        client.sign_up(
            ClientId=COGNITO_CLIENT_ID,
            Username=username,
            Password=password,
            UserAttributes=[{"Name": "email", "Value": email}]
        )
        print("✅ Sign-up successful! Check your email to confirm your account.")
        return True
    except client.exceptions.UsernameExistsException:
        print("❌ Username already exists.")
        return False
    except Exception as e:
        print("❌ Sign-up failed:", e)
        return False

def confirm_sign_up(username, code):
    client = boto3.client("cognito-idp", region_name=REGION)
    try:
        client.confirm_sign_up(ClientId=COGNITO_CLIENT_ID, Username=username, ConfirmationCode=code)
        print("✅ Account confirmed! You can now log in.")
    except Exception as e:
        print("❌ Confirmation failed:", e)

def get_cognito_token(username, password):
    client = boto3.client("cognito-idp", region_name=REGION)
    try:
        resp = client.initiate_auth(
            AuthFlow="USER_PASSWORD_AUTH",
            AuthParameters={"USERNAME": username, "PASSWORD": password},
            ClientId=COGNITO_CLIENT_ID
        )
        return resp["AuthenticationResult"]["IdToken"]
    except Exception as e:
        print("❌ Login failed:", e)
        return None

# -------------------------------
# DynamoDB Helpers
# -------------------------------
def list_devices():
    if DEVICES_TABLE_NAME:
        dynamodb = boto3.resource("dynamodb", region_name=REGION)
        table = dynamodb.Table(DEVICES_TABLE_NAME)
        response = table.scan(ProjectionExpression="device_id")
        return [item["device_id"] for item in response.get("Items", [])]
    else:
        return ["smart-fleet-1", "smart-fleet-2", "smart-fleet-3"]

def get_latest_telemetry(device_id):
    if TELEMETRY_TABLE_NAME:
        dynamodb = boto3.resource("dynamodb", region_name=REGION)
        table = dynamodb.Table(TELEMETRY_TABLE_NAME)
        response = table.query(
            KeyConditionExpression="device_id = :d",
            ExpressionAttributeValues={":d": device_id},
            ScanIndexForward=False,
            Limit=1
        )
        items = response.get("Items", [])
        if items:
            return items[0]
    return None

# -------------------------------
# API Gateway Command Sender
# -------------------------------
def send_command(token, device_id, action):
    headers = {"Authorization": token, "Content-Type": "application/json"}
    payload = {"device_id": device_id, "action": action}
    r = requests.post(API_GATEWAY_URL, headers=headers, json=payload)
    if r.ok:
        print(f"✅ Command sent to {device_id}")
    else:
        print(f"❌ Failed to send command: {r.status_code} {r.text}")

# -------------------------------
# CLI
# -------------------------------
def main():
    print("=== SmartFleet CLI ===")
    choice = input("Do you want to (1) Sign Up or (2) Log In? ")

    username = input("Username: ")
    password = getpass.getpass("Password: ")

    if choice == "1":
        email = input("Email: ")
        if cognito_sign_up(username, password, email):
            code = input("Enter confirmation code sent to your email: ")
            confirm_sign_up(username, code)

    token = get_cognito_token(username, password)
    if not token:
        print("❌ Cannot proceed without login. Exiting.")
        return
    print("✅ Authentication successful!\n")

    devices = list_devices()
    print(f"Available devices: {', '.join(devices)}")

    while True:
        device_id = input("Select device: ")
        if device_id not in devices:
            print("❌ Invalid device ID")
            continue

        telemetry = get_latest_telemetry(device_id)
        if telemetry:
            print("Latest telemetry:")
            for k, v in telemetry.items():
                if k != "deviceId":
                    print(f"  {k}: {v}")
        else:
            print("No telemetry found for this device.")

        action = input("Enter command to send (move/stop/etc): ")
        send_command(token, device_id, action)

        cont = input("Send another command? (y/n): ").lower()
        if cont != "y":
            break

    print("Exiting SmartFleet CLI. Goodbye!")

if __name__ == "__main__":
    main()
