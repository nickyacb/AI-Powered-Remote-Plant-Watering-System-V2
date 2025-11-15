import aws_cdk as core
import aws_cdk.assertions as assertions

from remote_water_plant.remote_water_plant_stack import RemoteWaterPlantStack

# example tests. To run these tests, uncomment this file along with the example
# resource in remote_water_plant/remote_water_plant_stack.py
def test_sqs_queue_created():
    app = core.App()
    stack = RemoteWaterPlantStack(app, "remote-water-plant")
    template = assertions.Template.from_stack(stack)

#     template.has_resource_properties("AWS::SQS::Queue", {
#         "VisibilityTimeout": 300
#     })
