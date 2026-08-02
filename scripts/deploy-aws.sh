#!/bin/bash

# AWS Deployment Script for Multi-Cloud Disaster Recovery Platform
# Prerequisites:
#   - AWS CLI installed and configured
#   - Docker installed
#   - An ECS cluster already created (or we will create a simple one)
#   - A VPC and subnets available
#   - An Application Load Balancer (ALB) or Network Load Balancer (NLB) - we will create a simple one

set -e

# Configuration
PROJECT_NAME="multi-cloud-dr"
AWS_REGION="us-east-1"
ECLUSTER_NAME="${PROJECT_NAME}-cluster"
SERVICE_NAME_BACKEND="${PROJECT_NAME}-backend"
SERVICE_NAME_FRONTEND="${PROJECT_NAME}-frontend"
REPOSITORY_NAME="${PROJECT_NAME}-repo"

# Build and push Docker images to ECR
echo "Building and pushing Docker images to ECR..."

# Create ECR repository if it doesn't exist
aws ecr describe-repositories --repository-names "${REPOSITORY_NAME}" --region "${AWS_REGION}" >/dev/null 2>&1 || \
aws ecr create-repository --repository-name "${REPOSITORY_NAME}" --region "${AWS_REGION}"

# Get the ECR login password and authenticate Docker
aws ecr get-login-password --region "${AWS_REGION}" | docker login --username AWS --password-stdin "${ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.acm"

# Build and push backend image
cd backend
docker build -t "${ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com/${REPOSITORY_NAME}:backend" .
docker push "${ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com/${REPOSITORY_NAME}:backend"
cd ..

# Build and push frontend image
cd frontend
docker build -t "${ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com/${REPOSITORY_NAME}:frontend" .
docker push "${ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com/${REPOSITORY_NAME}:frontend"
cd ..

# Create ECS cluster if it doesn't exist
aws ecs describe-clusters --cluster "${ECLUSTER_NAME}" --region "${AWS_REGION}" >/dev/null 2>&1 || \
aws ecs create-cluster --cluster-name "${ECLUSTER_NAME}" --region "${AWS_REGION}"

# Task definition for backend
cat > backend-taskdef.json <<EOF
{
  "family": "${SERVICE_NAME_BACKEND}",
  "networkMode": "awsvpc",
  "requiresCompatibilities": [
    "FARGATE"
  ],
  "cpu": "256",
  "memory": "512",
  "containerDefinitions": [
    {
      "name": "backend",
      "image": "${ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com/${REPOSITORY_NAME}:backend",
      "portMappings": [
        {
          "containerPort": 8000,
          "protocol": "tcp"
        }
      ],
      "essential": true,
      "environment": [
        {
          "name": "POSTGRES_SERVER",
          "value": "YOUR_POSTGRES_ENDPOINT"
        },
        {
          "name": "POSTGRES_USER",
          "value": "postgres"
        },
        {
          "name": "POSTGRES_PASSWORD",
          "value": "YOUR_POSTGRES_PASSWORD"
        },
        {
          "name": "POSTGRES_DB",
          "value": "dr_platform"
        },
        {
          "name": "POSTGRES_PORT",
          "value": "5432"
        },
        {
          "name": "SIMULATION_MODE",
          "value": "false"
        },
        {
          "name": "AWS_SERVICE_URL",
          "value": "YOUR_AWS_SERVICE_HEALTH_ENDPOINT"
        },
        {
          "name": "AZURE_SERVICE_URL",
          "value": "YOUR_AZURE_SERVICE_HEALTH_ENDPOINT"
        }
      ],
      "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
          "awslogs-group": "/ecs/${SERVICE_NAME_BACKEND}",
          "awslogs-region": "${AWS_REGION}",
          "awslogs-stream-prefix": "ecs"
        }
      }
    }
  ]
}
EOF

# Register task definition for backend
aws ecs register-task-definition --cli-input-json file://backend-taskdef.json --region "${AWS_REGION}"

# Task definition for frontend
cat > frontend-taskdef.json <<EOF
{
  "family": "${SERVICE_NAME_FRONTEND}",
  "networkMode": "awsvpc",
  "requiresCompatibilities": [
    "FARGATE"
  ],
  "cpu": "256",
  "memory": "512",
  "containerDefinitions": [
    {
      "name": "frontend",
      "image": "${ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com/${REPOSITORY_NAME}:frontend",
      "portMappings": [
        {
          "containerPort": 80,
          "protocol": "tcp"
        }
      ],
      "essential": true,
      "environment": [
        {
          "name": "REACT_APP_API_URL",
          "value": "http://YOUR_BACKEND_LOAD_BALANCER_DNS/api/v1"
        }
      ],
      "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
          "awslogs-group": "/ecs/${SERVICE_NAME_FRONTEND}",
          "awslogs-region": "${AWS_REGION}",
          "awslogs-stream-prefix": "ecs"
        }
      }
    }
  ]
}
EOF

# Register task definition for frontend
aws ecs register-task-definition --cli-input-json file://frontend-taskdef.json --region "${AWS_REGION}"

# Create security group for the services (allowing HTTP inbound)
SG_ID=$(aws ec2 create-security-group --group-name "${PROJECT_NAME}-sg" --description "Security group for ${PROJECT_NAME}" --vpc-id YOUR_VPC_ID --query 'GroupId' --output text --region "${AWS_REGION}")
aws ec2 authorize-security-group-ingress --group-id "${SG_ID}" --protocol tcp --port 80 --cidr 0.0.0.0/0 --region "${AWS_REGION}"
aws ec2 authorize-security-group-ingress --group-id "${SG_ID}" --protocol tcp --port 8000 --cidr 0.0.0.0/0 --region "${AWS_REGION}"

# Create the backend service
aws ecs create-service \
    --cluster "${ECLUSTER_NAME}" \
    --service-name "${SERVICE_NAME_BACKEND}" \
    --task-definition "${SERVICE_NAME_BACKEND}" \
    --desired-count 2 \
    --launch-type FARGATE \
    --network-configuration "awsvpcConfiguration={subnets=[YOUR_SUBNET_ID1,YOUR_SUBNET_ID2],securityGroups=[${SG_ID}],assignPublicIp=true}" \
    --region "${AWS_REGION}"

# Create the frontend service
aws ecs create-service \
    --cluster "${ECLUSTER_NAME}" \
    --service-name "${SERVICE_NAME_FRONTEND}" \
    --task-definition "${SERVICE_NAME_FRONTEND}" \
    --desired-count 2 \
    --launch-type FARGATE \
    --network-configuration "awsvpcConfiguration={subnets=[YOUR_SUBNET_ID1,YOUR_SUBNET_ID2],securityGroups=[${SG_ID}],assignPublicIp=true}" \
    --region "${AWS_REGION}"

# Create an Application Load Balancer (optional, for production)
# For simplicity, we are using public IPs and direct access to the containers.
# In production, you would want to put an ALB in front of the services.

echo "Deployment to AWS ECS Fargate completed."
echo "Note: You need to replace placeholders (YOUR_VPC_ID, YOUR_SUBNET_ID1, YOUR_SUBNET_ID2, ACCOUNT_ID, etc.) with your actual values."