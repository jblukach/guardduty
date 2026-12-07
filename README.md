# guardduty

GuardDuty events from the default EventBridge buses in USE1 (`us-east-1`),
USE2 (`us-east-2`), and USW2 (`us-west-2`) are forwarded to the `guardduty`
event bus in USE2. That bus publishes all events with source `aws.guardduty`
to the `guardduty` SNS topic without severity or detail-type filtering.

## Deployment

- Deploy using credentials for the GuardDuty account.
- Each region must have the SSM String parameter `/account/guardduty` containing
  that same account's ID. Forwarding resolves this parameter at deployment time.
- Bootstrap all three regions with the `lukach` qualifier.
- Activate GuardDuty in each region separately; this app does not create detectors.

```sh
source .venv/bin/activate
cdk deploy --all
```

`GuarddutyStack` creates the central bus and topic first. The three
`GuarddutyForwarding` stacks then create regional forwarding rules and IAM roles
with permission to put events on that bus. The existing GitHub OIDC resources
remain in `GuarddutyStack`.

Use the `TopicArn` stack output to manually connect the SNS topic to AWS Chatbot
(Amazon Q Developer in chat applications) in USE2. No subscription or Chatbot
configuration is created here.

## GitHub Actions CI/CD

[.github/workflows/guardduty.yml](.github/workflows/guardduty.yml) follows the
[mcp workflow](https://github.com/jblukach/mcp/blob/main/.github/workflows/mcp.yml).
It runs tests, synthesizes, and deploys all four CDK stacks on relevant pushes
to `main`, on the first day of each month at 02:00 UTC, or via manual dispatch
from `main`. Template changes are included in the push trigger and uploaded
to S3 by the central stack deployment.

The workflow uses the existing `guardduty` CodeBuild GitHub Actions runner in
USE2. Set the repository Actions secret `ROLE` to the ARN of the GitHub OIDC
role created by `GuarddutyStack`. Authentication uses OIDC, not stored AWS keys.
Deployments are serialized to prevent overlapping CloudFormation updates.

## Manual forwarding deployment (no bootstrap)

`GuarddutyStack` manages a private S3 bucket in USE2 and uploads
[cloudformation/forwarding.json](cloudformation/forwarding.json) using CDK
`BucketDeployment`. Changes to the template are uploaded on the next deployment.
The bucket and uploaded template are retained when the stack is deleted; uploads
do not prune other objects in the bucket.

Use the `ForwardingTemplateUrl` stack output as the Amazon S3 URL in the
CloudFormation console, or upload the template file directly.
Create the forwarding stack in the source region, for example USW1 (`us-west-1`),
using the GuardDuty account. Acknowledge that CloudFormation will create IAM
resources, then create the stack. When using the S3 URL, the deploying identity
(and a CloudFormation execution role, if used) needs read access to the object.

The template uses the deploying account's ID automatically and contains no
private account values, CDK assets, bootstrap dependencies, or SSM dependencies.
It creates only an enabled default-bus forwarding rule and its IAM role, sending
all `aws.guardduty` events to the existing `guardduty` bus in `us-east-2`.
GuardDuty must be enabled in the source region and the central bus must already
exist in the same account. Cross-account forwarding is not configured.

Do not deploy this alongside an existing forwarding stack in the same region:
both rules would forward the same alerts and produce duplicate notifications.
The existing central bus, SNS topic, and Chatbot connection are unchanged.

## Validation

```sh
JSII_RUNTIME_PACKAGE_CACHE_ROOT="$HOME/.jsii-package-cache" python -m unittest discover -s tests
cdk synth '*'
```