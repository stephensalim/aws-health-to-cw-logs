# AWS Health Events to CloudWatch Logs

A serverless solution that captures AWS Health events from EventBridge and logs them to CloudWatch for monitoring and analysis.

## Architecture

### High-Level Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           AWS Account / Region                               │
│                                                                               │
│  ┌──────────────────┐                                                        │
│  │   AWS Health     │                                                        │
│  │   Dashboard      │  Emits health events for account/region               │
│  │                  │  (Service issues, scheduled changes, etc.)             │
│  └────────┬─────────┘                                                        │
│           │                                                                   │
│           │ Health Events                                                    │
│           │ (JSON payload)                                                   │
│           ▼                                                                   │
│  ┌──────────────────────────────────────────────────────────────────┐       │
│  │                    Amazon EventBridge                             │       │
│  │  ┌────────────────────────────────────────────────────────────┐  │       │
│  │  │  Event Rule: aws-health-events-rule                        │  │       │
│  │  │  ─────────────────────────────────────────────────────────  │  │       │
│  │  │  Event Pattern:                                            │  │       │
│  │  │    {                                                       │  │       │
│  │  │      "source": ["aws.health"]                             │  │       │
│  │  │    }                                                       │  │       │
│  │  │  State: ENABLED                                           │  │       │
│  │  └──────────────────────┬─────────────────────────────────────┘  │       │
│  └─────────────────────────┼────────────────────────────────────────┘       │
│                            │                                                  │
│                            │ Triggers on match                               │
│                            │                                                  │
│                            ▼                                                  │
│  ┌──────────────────────────────────────────────────────────────────┐       │
│  │                    AWS Lambda Function                            │       │
│  │  ┌────────────────────────────────────────────────────────────┐  │       │
│  │  │  Function: health-event-processor                          │  │       │
│  │  │  Runtime: Python 3.12                                      │  │       │
│  │  │  Timeout: 60 seconds                                       │  │       │
│  │  │  ─────────────────────────────────────────────────────────  │  │       │
│  │  │  Processing Steps:                                         │  │       │
│  │  │  1. Extract health event details from EventBridge payload │  │       │
│  │  │  2. Parse event metadata (type, category, service, etc.)  │  │       │
│  │  │  3. Format structured JSON log message                    │  │       │
│  │  │  4. Create/use daily log stream                           │  │       │
│  │  │  5. Write to CloudWatch Logs                              │  │       │
│  │  │  ─────────────────────────────────────────────────────────  │  │       │
│  │  │  Environment Variables:                                    │  │       │
│  │  │    LOG_GROUP_NAME: /aws/health-events/{stack-name}        │  │       │
│  │  └──────────────────────┬─────────────────────────────────────┘  │       │
│  └─────────────────────────┼────────────────────────────────────────┘       │
│                            │                                                  │
│                            │ Writes logs                                     │
│                            │                                                  │
│                            ▼                                                  │
│  ┌──────────────────────────────────────────────────────────────────┐       │
│  │                  Amazon CloudWatch Logs                           │       │
│  │  ┌────────────────────────────────────────────────────────────┐  │       │
│  │  │  Log Group: /aws/health-events/{stack-name}                │  │       │
│  │  │  Retention: 30 days (configurable)                         │  │       │
│  │  │  ─────────────────────────────────────────────────────────  │  │       │
│  │  │  Log Streams (daily):                                      │  │       │
│  │  │    ├─ health-events-2024-01-15                            │  │       │
│  │  │    ├─ health-events-2024-01-16                            │  │       │
│  │  │    └─ health-events-2024-01-17                            │  │       │
│  │  │  ─────────────────────────────────────────────────────────  │  │       │
│  │  │  Log Format: Structured JSON                              │  │       │
│  │  │    - timestamp, eventType, category                       │  │       │
│  │  │    - service, region, account                             │  │       │
│  │  │    - status, description, ARN                             │  │       │
│  │  │    - startTime, endTime, affectedEntitiesCount            │  │       │
│  │  └────────────────────────────────────────────────────────────┘  │       │
│  └─────────────────────────┬────────────────────────────────────────┘       │
│                            │                                                  │
│                            │ Query & Monitor                                 │
│                            ▼                                                  │
│  ┌──────────────────────────────────────────────────────────────────┐       │
│  │              CloudWatch Logs Insights / Dashboards                │       │
│  │  - Query health events by service, region, or category           │       │
│  │  - Create alarms for critical health events                       │       │
│  │  - Build dashboards for health event trends                       │       │
│  └──────────────────────────────────────────────────────────────────┘       │
│                                                                               │
└───────────────────────────────────────────────────────────────────────────────┘
```

### Component Details

#### 1. AWS Health Dashboard
- **Purpose**: AWS service that provides visibility into AWS service health and account-specific events
- **Event Types**:
  - **Issue**: Service disruptions, performance degradation
  - **Scheduled Change**: Planned maintenance, updates
  - **Account Notification**: Security notifications, billing alerts
- **Scope**: Account-level and region-specific events

#### 2. Amazon EventBridge Rule
- **Name**: `{stack-name}-health-events-rule`
- **Event Pattern**: Matches all events from `aws.health` source
- **State**: Always enabled
- **Target**: Lambda function for processing
- **Permissions**: Granted via Lambda resource policy

#### 3. AWS Lambda Function
- **Name**: `{stack-name}-health-event-processor`
- **Runtime**: Python 3.12
- **Memory**: 128 MB (default)
- **Timeout**: 60 seconds
- **Concurrency**: Unreserved (scales automatically)
- **IAM Permissions**:
  - `logs:CreateLogStream` - Create daily log streams
  - `logs:PutLogEvents` - Write log entries
  - `logs:DescribeLogStreams` - Get sequence tokens
- **Processing Logic**:
  1. Receives EventBridge event payload
  2. Extracts health event metadata
  3. Formats structured JSON log message
  4. Creates or reuses daily log stream
  5. Writes to CloudWatch Logs with sequence token

#### 4. Amazon CloudWatch Logs
- **Log Group**: `/aws/health-events/{stack-name}`
- **Retention**: Configurable (default: 30 days)
- **Log Streams**: One per day (`health-events-YYYY-MM-DD`)
- **Encryption**: Server-side encryption at rest
- **Access**: Via CloudWatch Logs console, CLI, or API

### Data Flow

```
AWS Health Event → EventBridge → Lambda → CloudWatch Logs
     (JSON)         (Filter)    (Process)    (Store)
```

1. **Event Generation**: AWS Health Dashboard detects service issues or scheduled changes
2. **Event Routing**: EventBridge captures events matching the rule pattern
3. **Event Processing**: Lambda extracts, formats, and enriches event data
4. **Log Storage**: CloudWatch Logs stores structured JSON for querying and analysis
5. **Monitoring**: CloudWatch Logs Insights enables querying and alerting

### Infrastructure as Code

All resources are defined in `template.yaml` using AWS SAM (Serverless Application Model):
- CloudFormation-based deployment
- Automatic IAM role creation
- Built-in Lambda packaging
- Parameter-driven configuration

## Features

- Automatic capture of all AWS Health events
- Structured JSON logging with key event details
- Daily log streams for easy organization
- Configurable log retention period
- Error handling and monitoring

## Prerequisites

- AWS CLI configured with appropriate permissions
- AWS SAM CLI installed
- Python 3.11 or later

## Deployment

1. **Clone and navigate to the project directory**

2. **Deploy using SAM**:
   ```bash
   chmod +x deploy.sh
   ./deploy.sh
   ```

   Or manually:
   ```bash
   sam build
   sam deploy --guided
   ```

3. **Verify deployment**:
   - Check CloudFormation stack in AWS Console
   - Verify EventBridge rule is created and enabled
   - Confirm Lambda function is deployed

## Configuration

### Parameters

- `LogGroupRetentionDays`: CloudWatch log retention period (default: 30 days)

### Environment Variables

The Lambda function uses:
- `LOG_GROUP_NAME`: CloudWatch Log Group name (automatically set)

## Log Format

Each health event is logged as structured JSON:

```json
{
  "timestamp": "2024-01-15T10:30:00Z",
  "eventType": "AWS_EC2_INSTANCE_STORE_DRIVE_PERFORMANCE_DEGRADED",
  "category": "issue",
  "service": "EC2",
  "region": "us-east-1",
  "account": "123456789012",
  "status": "open",
  "description": "Performance degradation of instance store drives",
  "arn": "arn:aws:health:us-east-1::event/EC2/AWS_EC2_INSTANCE_STORE_DRIVE_PERFORMANCE_DEGRADED/123",
  "startTime": "2024-01-15T10:00:00Z",
  "endTime": null,
  "lastUpdated": "2024-01-15T10:30:00Z",
  "affectedEntitiesCount": 5
}
```

## Monitoring

### CloudWatch Logs

- Log Group: `/aws/health-events/{stack-name}`
- Log Streams: `health-events-YYYY-MM-DD`

### Lambda Metrics

Monitor these CloudWatch metrics:
- `Duration`: Function execution time
- `Errors`: Function errors
- `Invocations`: Number of health events processed

## Troubleshooting

### Common Issues

1. **No events appearing in logs**:
   - Verify EventBridge rule is enabled
   - Check Lambda function permissions
   - Ensure AWS Health events are occurring in your account

2. **Lambda timeout errors**:
   - Increase function timeout in template.yaml
   - Check CloudWatch Logs for detailed error messages

3. **Permission errors**:
   - Verify IAM roles have correct permissions
   - Check CloudWatch Logs access

### Testing

To test the solution, you can create a test event:

```bash
aws events put-events --entries file://test-event.json
```

## Cleanup

To remove all resources:

```bash
aws cloudformation delete-stack --stack-name aws-health-events-logger
```

## Cost Considerations

- Lambda: Pay per invocation (health events are typically infrequent)
- CloudWatch Logs: Storage and ingestion costs
- EventBridge: No additional cost for AWS Health events

## Security

- Lambda function has minimal IAM permissions
- CloudWatch Logs encrypted at rest
- No sensitive data exposure in logs