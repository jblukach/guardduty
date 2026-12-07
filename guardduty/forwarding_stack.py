from aws_cdk import (
    ArnFormat,
    Stack,
    aws_events as _events,
    aws_events_targets as _targets,
    aws_ssm as _ssm
)

from constructs import Construct

class ForwardingStack(Stack):

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        account = _ssm.StringParameter.value_for_string_parameter(
            self, '/account/guardduty'
        )

        bus = _events.EventBus.from_event_bus_arn(
            self, 'bus',
            self.format_arn(
                service = 'events',
                region = 'us-east-2',
                account = account,
                resource = 'event-bus',
                resource_name = 'guardduty',
                arn_format = ArnFormat.SLASH_RESOURCE_NAME
            )
        )

        forwarding = _events.Rule(
            self, 'forwarding',
            event_pattern = _events.EventPattern(
                source = ['aws.guardduty']
            )
        )
        forwarding.add_target(_targets.EventBus(bus))
