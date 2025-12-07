import aws_cdk as core
import aws_cdk.assertions as assertions

from iot_smart_fleet.iot_smart_fleet_stack import IotSmartFleetStack

# example tests. To run these tests, uncomment this file along with the example
# resource in iot_smart_fleet/iot_smart_fleet_stack.py
def test_sqs_queue_created():
    app = core.App()
    stack = IotSmartFleetStack(app, "iot-smart-fleet")
    template = assertions.Template.from_stack(stack)

#     template.has_resource_properties("AWS::SQS::Queue", {
#         "VisibilityTimeout": 300
#     })
