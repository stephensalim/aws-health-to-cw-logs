import json
import boto3
import os
from datetime import datetime
from typing import Dict, Any

# Initialize CloudWatch Logs client
logs_client = boto3.client('logs')

def lambda_handler(event: Dict[str, Any], context) -> Dict[str, Any]:
    """
    Process AWS Health events from EventBridge and log them to CloudWatch
    
    Args:
        event: EventBridge event containing AWS Health information
        context: Lambda context object
    
    Returns:
        Dict containing processing status
    """
    
    try:
        log_group_name = os.environ['LOG_GROUP_NAME']
        
        # Extract health event details
        health_event = extract_health_event_details(event)
        
        # Create log message
        log_message = create_log_message(health_event)
        
        # Send to CloudWatch Logs
        send_to_cloudwatch(log_group_name, log_message)
        
        print(f"Successfully processed health event: {health_event.get('eventTypeCode', 'Unknown')}")
        
        return {
            'statusCode': 200,
            'body': json.dumps({
                'message': 'Health event processed successfully',
                'eventArn': health_event.get('arn', 'Unknown')
            })
        }
        
    except Exception as e:
        print(f"Error processing health event: {str(e)}")
        print(f"Event data: {json.dumps(event, default=str)}")
        
        return {
            'statusCode': 500,
            'body': json.dumps({
                'message': 'Error processing health event',
                'error': str(e)
            })
        }

def extract_health_event_details(event: Dict[str, Any]) -> Dict[str, Any]:
    """
    Extract relevant details from the AWS Health event
    
    Args:
        event: Raw EventBridge event
        
    Returns:
        Dict containing extracted health event details
    """
    
    detail = event.get('detail', {})
    
    return {
        'timestamp': event.get('time', datetime.utcnow().isoformat()),
        'source': event.get('source', 'aws.health'),
        'region': event.get('region', 'unknown'),
        'account': event.get('account', 'unknown'),
        'eventTypeCode': detail.get('eventTypeCode', 'Unknown'),
        'eventTypeCategory': detail.get('eventTypeCategory', 'Unknown'),
        'service': detail.get('service', 'Unknown'),
        'eventDescription': detail.get('eventDescription', [{}])[0].get('latestDescription', 'No description available'),
        'arn': detail.get('arn', 'Unknown'),
        'startTime': detail.get('startTime', 'Unknown'),
        'endTime': detail.get('endTime', 'Unknown'),
        'lastUpdatedTime': detail.get('lastUpdatedTime', 'Unknown'),
        'statusCode': detail.get('statusCode', 'Unknown'),
        'affectedEntities': detail.get('affectedEntities', []),
        'rawEvent': event
    }

def create_log_message(health_event: Dict[str, Any]) -> str:
    """
    Create a structured log message from health event details
    
    Args:
        health_event: Extracted health event details
        
    Returns:
        Formatted log message string
    """
    
    log_data = {
        'timestamp': health_event['timestamp'],
        'eventType': health_event['eventTypeCode'],
        'category': health_event['eventTypeCategory'],
        'service': health_event['service'],
        'region': health_event['region'],
        'account': health_event['account'],
        'status': health_event['statusCode'],
        'description': health_event['eventDescription'],
        'arn': health_event['arn'],
        'startTime': health_event['startTime'],
        'endTime': health_event['endTime'],
        'lastUpdated': health_event['lastUpdatedTime'],
        'affectedEntitiesCount': len(health_event['affectedEntities'])
    }
    
    return json.dumps(log_data, default=str, separators=(',', ':'))

def send_to_cloudwatch(log_group_name: str, message: str) -> None:
    """
    Send log message to CloudWatch Logs
    
    Args:
        log_group_name: CloudWatch Log Group name
        message: Log message to send
    """
    
    # Generate log stream name with timestamp
    log_stream_name = f"health-events-{datetime.utcnow().strftime('%Y-%m-%d')}"
    
    try:
        # Try to create log stream (will fail if it already exists, which is fine)
        logs_client.create_log_stream(
            logGroupName=log_group_name,
            logStreamName=log_stream_name
        )
    except logs_client.exceptions.ResourceAlreadyExistsException:
        # Log stream already exists, continue
        pass
    
    # Get sequence token for the log stream
    try:
        response = logs_client.describe_log_streams(
            logGroupName=log_group_name,
            logStreamNamePrefix=log_stream_name,
            limit=1
        )
        
        sequence_token = None
        if response['logStreams']:
            sequence_token = response['logStreams'][0].get('uploadSequenceToken')
        
        # Put log event
        put_log_events_params = {
            'logGroupName': log_group_name,
            'logStreamName': log_stream_name,
            'logEvents': [
                {
                    'timestamp': int(datetime.utcnow().timestamp() * 1000),
                    'message': message
                }
            ]
        }
        
        if sequence_token:
            put_log_events_params['sequenceToken'] = sequence_token
        
        logs_client.put_log_events(**put_log_events_params)
        
    except Exception as e:
        print(f"Error sending to CloudWatch: {str(e)}")
        raise