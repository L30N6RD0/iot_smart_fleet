import json
import random
import time
import threading
import ssl
import paho.mqtt.client as mqtt

# topic
TOPIC_TELEMETRY = "telemetry/topic"
TOPIC_COMMANDS = "commands/topic"

# Device certificates (for IoT Core)
CA_PATH = "simulator/certificates/AmazonRootCA1.pem"
CERT_PATH = "simulator/certificates/device-certificate.pem.crt"
KEY_PATH = "simulator/certificates/device-private.pem.key"

class SimulatedDevice:

    def __init__(self, device_id):

        with open("simulator/config.json") as f:
            config = json.load(f)

        AWS_IOT_ENDPOINT = config["AWS_IOT_ENDPOINT"]

        self.device_id = device_id
        self.client = mqtt.Client(client_id=device_id)

        self.client.tls_set(ca_certs=CA_PATH, certfile=CERT_PATH, keyfile=KEY_PATH,
                            tls_version=ssl.PROTOCOL_TLSv1_2)
        
        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message
        self.client.connect(AWS_IOT_ENDPOINT, 8883)
        self.running = True

    def on_connect(self, client, userdata, flags, rc):
        print(f"[{self.device_id}] Connected with result code {rc}")
        # Subscribe to commands
        self.client.subscribe(TOPIC_COMMANDS)

    def on_message(self, client, userdata, msg):

        ## turns mqtt into json
        command = json.loads(msg.payload.decode())

        if command.get("device_id") == self.device_id:
            print(f"[{self.device_id}] Received command: {command}")
            # Here you could simulate device action
            if command.get("action") == "stop":
                print(f"[{self.device_id}] Stopping device.")
            elif command.get("action") == "move":
                print(f"[{self.device_id}] Moving device.")

    def send_telemetry(self):
        while self.running:
            telemetry = {
                "device_id": self.device_id,
                "temperature": random.randint(60, 100),
                "battery": random.randint(10, 100),
                "speed": random.randint(0, 130),
                "fault_code": random.choice([None, "E101", "E202", None])
            }
            self.client.publish(TOPIC_TELEMETRY, json.dumps(telemetry))
            print(f"[{self.device_id}] Sent telemetry: {telemetry}")
            time.sleep(5)  # every 5 seconds send telemetry data

    def start(self):
        threading.Thread(target=self.send_telemetry, daemon=True).start()
        self.client.loop_start()

    def stop(self):
        self.running = False
        self.client.loop_stop()


# Simulate multiple devices
devices = [SimulatedDevice(f"smart-fleet-{i}") for i in range(1, 4)]
for device in devices:
    device.start()

# Run indefinitely
try:
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    print("Stopping simulation...")
    for device in devices:
        device.stop()
