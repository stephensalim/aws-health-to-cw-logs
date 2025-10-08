#!/bin/bash

# AWS Health Events to CloudWatch Logs - Deployment Script

STACK_NAME="aws-health-events-logger"
REGION="us-east-1"  # Change this to your preferred region

echo "Deploying AWS Health Events Logger..."
echo "Stack Name: $STACK_NAME"
echo "Region: $REGION"

# Build and deploy using SAM
sam build

if [ $? -eq 0 ]; then
    echo "Build successful. Deploying..."
    sam deploy \
        --stack-name $STACK_NAME \
        --region $REGION \
        --capabilities CAPABILITY_IAM \
        --no-confirm-changeset \
        --no-fail-on-empty-changeset \
        --resolve-s3 
    
    if [ $? -eq 0 ]; then
        echo "Deployment successful!"
        echo ""
        echo "Stack outputs:"
        aws cloudformation describe-stacks \
            --stack-name $STACK_NAME \
            --region $REGION \
            --query 'Stacks[0].Outputs' \
            --output table
    else
        echo "Deployment failed!"
        exit 1
    fi
else
    echo "Build failed!"
    exit 1
fi