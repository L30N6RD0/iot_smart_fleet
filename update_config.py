import boto3
import json
import os
import sys

STACK_NAME = "IotSmartFleetStack"
CONFIG_FILE = "interface/config.json"

# Get all outputs from the CloudFormation stack
def get_stack_outputs(stack_name):
 
    cf = boto3.client("cloudformation")
    
    try:
        response = cf.describe_stacks(StackName=stack_name)
        if not response["Stacks"]:
            print(f"❌ Stack {stack_name} not found")
            return None
        
        stack = response["Stacks"][0]
        outputs = {output["OutputKey"]: output["OutputValue"] for output in stack.get("Outputs", [])}
        return outputs
    except Exception as e:
        print(f"❌ Error getting stack outputs: {e}")
        return None

# Update config.json with actual values from stack outputs
def update_config():


    outputs = get_stack_outputs(STACK_NAME)
    if not outputs:
        sys.exit(1)
    
    # Get region from stack or use default
    region = outputs.get("ApiUrl", "").split(".")[-3] if "ApiUrl" in outputs else "eu-central-1"
    
    # Build config
    api_url = outputs.get("ApiUrl", "")
    if api_url and not api_url.endswith("/send-command"):
        api_url = api_url.rstrip("/") + "/send-command"
    
    config = {
        "API_GATEWAY_URL": api_url,
        "COGNITO_USER_POOL_ID": outputs.get("UserPoolId", ""),
        "COGNITO_USER_POOL_CLIENT_ID": outputs.get("UserPoolClientId", ""),
        "REGION": region
    }
    
    # Ensure directory exists
    os.makedirs(os.path.dirname(CONFIG_FILE), exist_ok=True)
    
    # Write config file
    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=4)
    
    print(f"  - Updated {CONFIG_FILE} with values from stack {STACK_NAME}")
    print(f"  - API Gateway URL: {config['API_GATEWAY_URL']}")
    print(f"  - User Pool ID: {config['COGNITO_USER_POOL_ID']}")
    print(f"  - User Pool Client ID: {config['COGNITO_USER_POOL_CLIENT_ID']}")
    print(f"  - Region: {config['REGION']}")

if __name__ == "__main__":
    update_config()

