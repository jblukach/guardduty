#!/usr/bin/env python3
import os

os.environ.setdefault('JSII_RUNTIME_PACKAGE_CACHE_ROOT', os.path.expanduser('~/.jsii-package-cache'))

import aws_cdk as cdk

from guardduty.guardduty_stack import GuarddutyStack

app = cdk.App()

GuarddutyStack(
    app, 'GuarddutyStack',
    env = cdk.Environment(
        account = os.getenv('CDK_DEFAULT_ACCOUNT'),
        region = 'us-east-2'
    ),
    synthesizer = cdk.DefaultStackSynthesizer(
        qualifier = 'lukach'
    )
)

cdk.Tags.of(app).add('Alias','osint')
cdk.Tags.of(app).add('Domain','lukach.io')
cdk.Tags.of(app).add('GitHub','https://github.com/jblukach/guardduty')

app.synth()