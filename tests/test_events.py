import unittest

from aws_cdk import App, Environment
from aws_cdk.assertions import Match, Template

from guardduty.forwarding_stack import ForwardingStack
from guardduty.guardduty_stack import GuarddutyStack


class GuarddutyEventsTests(unittest.TestCase):

    def test_forwarding_template_is_deployed_to_a_private_retained_bucket(self):
        stack = GuarddutyStack(
            App(), 'Central',
            env = Environment(account = '123456789012', region = 'us-east-2')
        )
        template = Template.from_stack(stack)
        template.resource_count_is('AWS::S3::Bucket', 1)
        buckets = template.find_resources('AWS::S3::Bucket')
        bucket_id, bucket = next(iter(buckets.items()))
        self.assertEqual(bucket['DeletionPolicy'], 'Retain')
        template.has_resource_properties('AWS::S3::Bucket', {
            'BucketName': 'guardduty-cloudformation-123456789012-use2',
            'PublicAccessBlockConfiguration': {
                'BlockPublicAcls': True,
                'BlockPublicPolicy': True,
                'IgnorePublicAcls': True,
                'RestrictPublicBuckets': True
            },
            'OwnershipControls': {
                'Rules': [{'ObjectOwnership': 'BucketOwnerEnforced'}]
            },
            'BucketEncryption': {
                'ServerSideEncryptionConfiguration': [{
                    'ServerSideEncryptionByDefault': {'SSEAlgorithm': 'AES256'}
                }]
            }
        })
        template.resource_count_is('Custom::CDKBucketDeployment', 1)
        template.has_resource_properties('Custom::CDKBucketDeployment', {
            'DestinationBucketName': {'Ref': bucket_id},
            'Prune': False,
            'SourceBucketNames': Match.any_value(),
            'SourceObjectKeys': Match.any_value()
        })
        template.has_output('ForwardingTemplateUrl', {
            'Value': Match.any_value()
        })

    def test_central_bus_publishes_guardduty_events_to_sns(self):
        stack = GuarddutyStack(
            App(), 'Central',
            env = Environment(account = '123456789012', region = 'us-east-2')
        )
        template = Template.from_stack(stack)
        template.resource_count_is('AWS::Events::EventBus', 1)
        template.has_resource_properties('AWS::Events::EventBus', {
            'Name': 'guardduty'
        })
        bus_id = next(iter(template.find_resources('AWS::Events::EventBus')))
        topics = template.find_resources('AWS::SNS::Topic')
        self.assertEqual(len(topics), 1)
        topic_id = next(iter(topics))
        template.has_resource_properties('AWS::Events::Rule', {
            'EventBusName': {'Ref': bus_id},
            'EventPattern': Match.object_equals({'source': ['aws.guardduty']}),
            'Targets': Match.array_with([Match.object_equals({
                'Arn': {'Ref': topic_id},
                'Id': Match.any_value()
            })])
        })
        template.has_resource_properties('AWS::SNS::TopicPolicy', {
            'PolicyDocument': {
                'Statement': Match.array_with([Match.object_like({
                    'Action': 'sns:Publish',
                    'Effect': 'Allow',
                    'Principal': {'Service': 'events.amazonaws.com'},
                    'Resource': {'Ref': topic_id}
                })])
            }
        })
        template.resource_count_is('AWS::SNS::Subscription', 0)

    def test_each_region_forwards_all_guardduty_events_to_use2(self):
        for region in ['us-east-1', 'us-east-2', 'us-west-2']:
            with self.subTest(region = region):
                stack = ForwardingStack(
                    App(), 'Forwarding',
                    env = Environment(account = '123456789012', region = region)
                )
                template = Template.from_stack(stack)
                parameters = template.to_json()['Parameters']
                account_parameter = next(
                    name for name, properties in parameters.items()
                    if properties.get('Default') == '/account/guardduty'
                )
                self.assertEqual(
                    parameters[account_parameter]['Type'],
                    'AWS::SSM::Parameter::Value<String>'
                )
                bus_arn = {'Fn::Join': ['', [
                    'arn:',
                    {'Ref': 'AWS::Partition'},
                    ':events:us-east-2:',
                    {'Ref': account_parameter},
                    ':event-bus/guardduty'
                ]]}
                template.resource_count_is('AWS::Events::Rule', 1)
                rule = next(iter(template.find_resources('AWS::Events::Rule').values()))
                self.assertNotIn('EventBusName', rule['Properties'])
                template.has_resource_properties('AWS::Events::Rule', {
                    'EventPattern': Match.object_equals({
                        'source': ['aws.guardduty']
                    }),
                    'Targets': Match.array_with([Match.object_equals({
                        'Arn': bus_arn,
                        'Id': Match.any_value(),
                        'RoleArn': Match.any_value()
                    })])
                })
                template.has_resource_properties('AWS::IAM::Role', {
                    'AssumeRolePolicyDocument': {
                        'Statement': Match.array_with([Match.object_like({
                            'Action': 'sts:AssumeRole',
                            'Effect': 'Allow',
                            'Principal': {'Service': 'events.amazonaws.com'}
                        })])
                    }
                })
                template.has_resource_properties('AWS::IAM::Policy', {
                    'PolicyDocument': {
                        'Statement': Match.array_with([Match.object_equals({
                            'Action': 'events:PutEvents',
                            'Effect': 'Allow',
                            'Resource': bus_arn
                        })])
                    }
                })
                template.resource_count_is('AWS::Events::EventBus', 0)
                template.resource_count_is('AWS::SNS::Topic', 0)


if __name__ == '__main__':
    unittest.main()
