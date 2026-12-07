#!/usr/bin/env python3
import os

os.environ.setdefault('JSII_RUNTIME_PACKAGE_CACHE_ROOT', os.path.expanduser('~/.jsii-package-cache'))

import aws_cdk as cdk

from guardduty.guardduty_stack import GuarddutyStack
from guardduty.forwarding_stack import ForwardingStack

app = cdk.App()

central = GuarddutyStack(
    app, 'GuarddutyStack',
    env = cdk.Environment(
        account = os.getenv('CDK_DEFAULT_ACCOUNT'),
        region = 'us-east-2'
    ),
    synthesizer = cdk.DefaultStackSynthesizer(
        qualifier = 'lukach'
    )
)

for alias, region in [
    ('USE1', 'us-east-1'),
    ('USE2', 'us-east-2'),
    ('USW2', 'us-west-2')
]:
    forwarding = ForwardingStack(
        app, 'GuarddutyForwarding'+alias,
        env = cdk.Environment(
            account = os.getenv('CDK_DEFAULT_ACCOUNT'),
            region = region
        ),
        synthesizer = cdk.DefaultStackSynthesizer(
            qualifier = 'lukach'
        )
    )
    forwarding.add_stack_dependency(central)

cdk.Tags.of(app).add('Alias','guardduty')
cdk.Tags.of(app).add('Domain','lukach.io')
cdk.Tags.of(app).add('GitHub','https://github.com/jblukach/guardduty')

app.synth()