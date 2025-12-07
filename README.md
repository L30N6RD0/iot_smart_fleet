# IoT Smart Fleet Management System

A comprehensive AWS-based IoT fleet management system that enables real-time telemetry collection, command distribution, and automated alerting for connected devices.

## Overview

This system provides end-to-end IoT device management with the following capabilities:

- **Real-time Telemetry Collection**: Devices send telemetry data (temperature, battery, speed, fault codes) to AWS IoT Core
- **Command Distribution**: Send commands (move, stop, etc.) to devices via API Gateway
- **Event-Driven Processing**: Telemetry flows through EventBridge to Lambda functions for processing
- **Data Storage**: Telemetry stored in DynamoDB and raw data archived in S3
- **Automated Alerting**: SNS notifications for critical conditions (high temperature, low battery)
- **Device Simulation**: Python-based simulator for testing with multiple virtual devices

## Architecture

The system has two main data flows:

### 1. User Command Flow (User → Devices)
```
┌──────────────┐
│     User     │
│  (CLI/UI)    │
└──────┬───────┘
       │
       ▼
┌──────────────┐
│ API Gateway  │
│  (REST API)  │
└──────┬───────┘
       │
       ▼
┌──────────────┐
│   Cognito    │
│ (Auth/User)  │
└──────┬───────┘
       │
       ▼
┌──────────────┐
│   Command    │
│   Lambda     │
└──────┬───────┘
       │
       ▼
┌──────────────┐
│  IoT Core    │
│ (commands/   │
│   topic)     │
└──────┬───────┘
       │
       ▼
┌──────────────┐
│   Devices    │
│ (Receive &   │
│  Execute)    │
└──────────────┘
```

### 2. Telemetry Flow (Devices → Storage/Analytics)
```
┌──────────────┐
│   Devices    │
│  (Publish    │
│  Telemetry)  │
└──────┬───────┘
       │
       ▼
┌──────────────┐
│  IoT Core    │
│ (telemetry/  │
│   topic)     │
└──────┬───────┘
       │
       ▼
┌──────────────┐
│  IoT Rule    │
│ (forwarder)  │
└──────┬───────┘
       │
       ▼
┌──────────────┐
│  Forwarder   │
│   Lambda     │
└──────┬───────┘
       │
       ▼
┌──────────────┐
│ EventBridge  │
│  Event Bus   │
└──────┬───────┘
       │
       ▼
┌─────────────────────────────┐
│  EventBridge Rules          │
│  ┌─────────┐ ┌──────────┐ │
│  │Telemetry│ │  Alert    │ │
│  │ Lambda  │ │  Lambda   │ │
│  └────┬────┘ └────┬─────┘ │
│       │           │        │
└───────┼───────────┼────────┘
        │           │
        ▼           ▼
┌──────────────┐ ┌──────────────┐
│  DynamoDB    │ │     SNS      │
│  (Telemetry) │ │  (Alerts)    │
└──────┬───────┘ └──────────────┘
       │
       ▼
┌──────────────┐
│     S3       │
│  (Archive)   │
└──────────────┘
```

## Prerequisites

- **AWS Account** with appropriate permissions
- **AWS CLI** configured with credentials
- **Python 3.11+**
- **Node.js 18+** (for CDK)
- **AWS CDK CLI** installed: `npm install -g aws-cdk`
- **Python dependencies**: See `requirements.txt` and `requirements-dev.txt`

## Setup

### 1. Clone and Install Dependencies

```bash
# Create and activate virtual environment
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install Python dependencies
pip install -r requirements.txt
pip install -r requirements-dev.txt

# Install CDK dependencies (if needed)
npm install
```

### 2. Configure AWS Credentials

Ensure your AWS CLI is configured:

```bash
aws configure
```

### 3. Bootstrap CDK (First Time Only)

```bash
cdk bootstrap
```

### 4. Deploy the Stack

```bash
cdk deploy
```

This will create:
- DynamoDB table for telemetry storage
- S3 bucket for raw data archive
- SNS topic for alerts
- EventBridge event bus and rules
- Lambda functions (forwarder, telemetry, alert, maintenance, command)
- API Gateway with Cognito authentication
- IoT Core topic rules

### 5. Update Configuration

After deployment, update the config file with actual values:

```bash
python update_config.py
```

This reads CloudFormation stack outputs and updates `interface/config.json` with resolved values.

### 6. Set Up Device Certificates (for Simulator)

If using the device simulator, you'll need IoT device certificates:

1. Go to AWS IoT Core → Security → Certificates
2. Create a certificate (or use an existing one)
3. Download:
   - Device certificate (`.pem.crt`)
   - Private key (`.pem.key`)
   - Root CA certificate (`AmazonRootCA1.pem`)
4. Place them in `simulator/certificates/`:
   - `device-certificate.pem.crt`
   - `device-private.pem.key`
   - `AmazonRootCA1.pem`

## Usage

### Device Simulator

Run the device simulator to generate telemetry data:

```bash
python simulator/device_simulator.py
```

This will:
- Connect 3 simulated devices (`smart-fleet-1`, `smart-fleet-2`, `smart-fleet-3`)
- Subscribe to `commands/topic` to receive commands
- Publish telemetry to `telemetry/topic` every 5 seconds
- Print received commands to console

### Command Line Interface

Send commands to devices via the CLI:

```bash
python interface/send_command_cli.py
```

**First-time setup:**
1. Choose option `1` to sign up
2. Enter username, password, and email
3. Check your email for confirmation code
4. Enter the confirmation code

**Sending commands:**
1. Choose option `2` to log in
2. Enter your credentials
3. Select a device from the list
4. Enter a command (e.g., `move`, `stop`)
5. The command will be sent via API Gateway → Lambda → IoT Core → Device

**Example session:**
```
=== SmartFleet CLI ===
Do you want to (1) Sign Up or (2) Log In? 2
Username: user@example.com
Password: ********
✅ Authentication successful!

Available devices: smart-fleet-1, smart-fleet-2, smart-fleet-3
Select device: smart-fleet-1
Enter command to send (move/stop/etc): move
✅ Command sent to smart-fleet-1
```

### Testing Commands

To verify that commands are working:

1. **Start the device simulator** in one terminal:
   ```bash
   python simulator/device_simulator.py
   ```

2. **Send a command** using the CLI in another terminal:
   ```bash
   python interface/send_command_cli.py
   ```

3. **Check the simulator output** - you should see:
   ```
   [smart-fleet-1] Received command: {'device_id': 'smart-fleet-1', 'action': 'move'}
   [smart-fleet-1] Moving device.
   ```

4. **Check CloudWatch Logs**:
   - Command Lambda: `/aws/lambda/IotSmartFleetStack-command*`
   - Look for "Command sent to {device_id}" messages

5. **Check IoT Core**:
   - Go to AWS IoT Core → Test
   - Subscribe to `commands/topic`
   - Send a command via CLI and verify the message appears

## Project Structure

```
iot-smart-fleet/
├── app.py                          # CDK app entry point
├── cdk.json                        # CDK configuration
├── requirements.txt                # Python dependencies
├── requirements-dev.txt           # Development dependencies
├── update_config.py                # Script to update config after deployment
│
├── iot_smart_fleet/
│   └── iot_smart_fleet_stack.py   # Main CDK stack definition
│
├── resources/                     # CDK constructs
│   ├── dynamo_telemetry_table.py  # DynamoDB table
│   ├── dynamo_devices_table.py    # Devices table (if used)
│   ├── lambda_processor.py        # Lambda function construct
│   ├── s3_archive_bucket.py       # S3 bucket
│   └── sns_alerts_topic.py        # SNS topic
│
├── lambda/
│   └── processor/
│       ├── alert.py                # Alert processing Lambda
│       ├── command.py              # Command handler Lambda
│       ├── forwarder.py            # EventBridge forwarder Lambda
│       ├── maintenance.py          # Maintenance Lambda
│       └── telemetry.py            # Telemetry processing Lambda
│
├── simulator/
│   ├── device_simulator.py        # Device simulator
│   ├── config.json                 # IoT endpoint config
│   └── certificates/               # Device certificates
│
└── interface/
    ├── send_command_cli.py         # CLI for sending commands
    └── config.json                 # API Gateway and Cognito config
```

## Key Components

### Lambda Functions

- **forwarder**: Receives IoT messages and forwards to EventBridge
- **telemetry**: Processes telemetry data, stores in DynamoDB and S3
- **alert**: Handles alert conditions (temperature > 80, battery < 20)
- **maintenance**: Handles maintenance conditions (speed > 120, fault codes)
- **command**: Receives API Gateway requests and publishes to IoT Core

### Data Flow

1. **User Command Flow** (User Interface → Devices):
   ```
   User (CLI) → API Gateway → Cognito (Auth) → Lambda (command) → 
   IoT Core (commands/topic) → Device
   ```
   - User authenticates via Cognito
   - API Gateway validates token
   - Command Lambda publishes to IoT Core
   - Device receives command via MQTT subscription

2. **Telemetry Flow** (Devices → Storage):
   ```
   Device → IoT Core (telemetry/topic) → IoT Rule → Lambda (forwarder) → 
   EventBridge → Lambda (telemetry) → DynamoDB + S3
   ```
   - Device publishes telemetry to IoT Core
   - IoT Rule triggers forwarder Lambda
   - EventBridge routes to processing Lambda
   - Data stored in DynamoDB and S3

3. **Alert Flow** (Event-Driven Alerts):
   ```
   EventBridge → Lambda (alert) → SNS → Email/SMS
   ```
   - EventBridge rules match alert conditions
   - Alert Lambda processes and sends notifications

## Monitoring and Debugging

### CloudWatch Logs

View Lambda function logs:
```bash
aws logs tail /aws/lambda/IotSmartFleetStack-telemetryTelemetryLambda --follow
aws logs tail /aws/lambda/IotSmartFleetStack-commandCommandLambda --follow
```

### DynamoDB

Query telemetry data:
```bash
aws dynamodb scan --table-name IotSmartFleetStack-TelemetryDB
```

### EventBridge

Check event bus activity in AWS Console:
- AWS Console → EventBridge → Event buses → Bus → Metrics

### IoT Core

Test MQTT messages:
- AWS Console → IoT Core → Test
- Subscribe to `telemetry/topic` or `commands/topic`
- Publish test messages

## Troubleshooting

### "Not authorized for the source" Error

- Ensure the EventBridge event bus has a resource-based policy allowing the Lambda role
- Check that the source in `forwarder.py` is not using `aws.*` prefix (use custom source like `iot.telemetry`)

### "USER_PASSWORD_AUTH flow not enabled"

- Ensure the Cognito User Pool Client has `generate_secret=False`
- Verify `auth_flows` includes `user_password=True`

### Config file has token placeholders

- Run `python update_config.py` after each `cdk deploy`
- This reads actual values from CloudFormation stack outputs

### No items in DynamoDB

- Check CloudWatch logs for the telemetry Lambda
- Verify the table name in environment variables
- Check IAM permissions for the Lambda role
- DynamoDB item count in console may be eventually consistent - use scan/query to verify

### Commands not reaching devices

1. Verify device simulator is running and connected
2. Check IoT Core Test client - subscribe to `commands/topic`
3. Verify command Lambda logs show successful publish
4. Check device certificates are valid and have IoT Core policies attached

## Security Considerations

- **Device Certificates**: Store securely, rotate regularly
- **Cognito**: Use strong password policies
- **IAM Roles**: Follow principle of least privilege
- **API Gateway**: Protected with Cognito authorizer
- **S3 Bucket**: Configure appropriate bucket policies
- **DynamoDB**: Enable encryption at rest

## Cost Optimization

- DynamoDB: Using PAY_PER_REQUEST billing mode
- Lambda: Configure appropriate memory and timeout
- S3: Consider lifecycle policies for old data
- EventBridge: Custom event bus (no additional cost for first 5 million events/month)

## Useful Commands

```bash
# CDK commands
cdk synth          # Synthesize CloudFormation template
cdk deploy         # Deploy stack
cdk diff           # Compare deployed vs current
cdk destroy        # Delete stack (careful!)

# Update config after deployment
python update_config.py

# Run simulator
python simulator/device_simulator.py

# Run CLI
python interface/send_command_cli.py
```

## License

This project is provided as-is for educational and development purposes.

## Contributing

1. Make changes to Lambda functions in `lambda/processor/`
2. Update CDK stack in `iot_smart_fleet/iot_smart_fleet_stack.py`
3. Test locally with simulator
4. Deploy with `cdk deploy`
5. Update config with `python update_config.py`

## Support

For issues or questions:
1. Check CloudWatch logs for errors
2. Verify all prerequisites are met
3. Ensure AWS credentials are configured
4. Review troubleshooting section above
