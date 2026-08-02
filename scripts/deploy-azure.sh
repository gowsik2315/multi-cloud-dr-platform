#!/bin/bash

# Azure Deployment Script for Multi-Cloud Disaster Recovery Platform
# Prerequisites:
#   - Azure CLI installed and logged in
#   - Docker installed
#   - An Azure Container Apps environment already created (or we will create a simple one)
#   - An Azure Container Registry (ACR) or we will use Docker Hub for simplicity

set -e

# Configuration
RESOURCE_GROUP="${RESOURCE_GROUP:-mc-dr-rg}"
LOCATION="${LOCATION:-eastus}"
ACR_NAME="${ACR_NAME:-macr$(openssl rand -hex 3)}"
CONAPPS_ENV="${CONAPPS_ENV:-mcdenv}"
CONAPPS_NAME="${CONAPPS_NAME:-mc-dapp}"
BACKEND_APP_NAME="${BACKEND_APP_NAME:-mc-backend}"
FRONTEND_APP_NAME="${FRONTEND_APP_NAME:-mc-frontend}"

# Create resource group
az group create --name "${RESOURCE_GROUP}" --location "${LOCATION}"

# Create Azure Container Registry
az acr create \
    --resource-group "${RESOURCE_GROUP}" \
    --name "${ACR_NAME}" \
    --sku Basic \
    --location "${LOCATION}"

# Login to ACR
az acr login --name "${ACR_NAME}"

# Build and push images to ACR
echo "Building and pushing Docker images to ACR..."

# Backend
cd backend
docker build -t "${ACR_NAME}.azurecr.io/backend:latest" .
docker push "${ACR_NAME}.azurecr.io/backend:latest"
cd ..

# Frontend
cd frontend
docker build -t "${ACR_NAME}.azurecr.io/frontend:latest" .
docker push "${ACR_NAME}.azurecr.io/frontend:latest"
cd ..

# Create Container Apps Environment
az containerapp env create \
    --name "${CONAPPS_ENV}" \
    --resource-group "${RESOURCE_GROUP}" \
    --location "${LOCATION}"

# Get the ID of the environment for later use
ENV_ID=$(az containerapp env show --name "${CONAPPS_ENV}" --resource-group "${RESOURCE_GROUP}" --query "id" -o tsv)

# Deploy backend container app
az containerapp create \
    --name "${BACKEND_APP_NAME}" \
    --resource-group "${RESOURCE_GROUP}" \
    --environment "${CONAPPS_ENV}" \
    --image "${ACR_NAME}.azurecr.io/backend:latest" \
    --target-port 8000 \
    --ingress 'external' \
    --target-port 8000 \
    --registry-server "${ACR_NAME}.azurecr.io" \
    --registry-username $(az acr credential show --name "${ACR_NAME}" --query "username" -o tsv) \
    --registry-password $(az acr credential show --name "${ACR_NAME}" --query "passwords[0].value" -o tsv) \
    --env-vars \
        POSTGRES_SERVER=YOUR_POSTGRES_SERVER \
        POSTGRES_USER=postgres \
        POSTGRES_PASSWORD=YOUR_POSTGRES_PASSWORD \
        POSTGRES_DB=dr_platform \
        POSTGRES_PORT=5432 \
        SIMULATION_MODE=false \
        AWS_SERVICE_URL=YOUR_AWS_SERVICE_HEALTH_ENDPOINT \
        AZURE_SERVICE_URL=YOUR_AZURE_SERVICE_HEALTH_ENDPOINT \
    --cpu 0.5 \
    --memory 1.0Gi \
    --min-replicas 1 \
    --max-replicas 3 \
    --scale-rule-name http \
    --scale-rule-http-concurrency 50 \
    --registry-server "${ACR_NAME}.azurecr.io"

# Deploy frontend container app
az containerapp create \
    --name "${FRONTEND_APP_NAME}" \
    --resource-group "${RESOURCE_GROUP}" \
    --environment "${CONAPPS_ENV}" \
    --image "${ACR_NAME}.azurecr.io/frontend:latest" \
    --target-port 80 \
    --ingress 'external' \
    --target-port 80 \
    --registry-server "${ACR_NAME}.azurecr.io" \
    --registry-username $(az acr credential show --name "${ACR_NAME}" --query "username" -o tsv) \
    --registry-password $(az acr credential show --name "${ACR_NAME}" --query "passwords[0].value" -o tsv) \
    --env-vars \
        REACT_APP_API_URL=https://${BACKEND_APP_NAME}.${REGION}.azurecontainerapps.io/api/v1 \
    --cpu 0.5 \
    --memory 1.0Gi \
    --min-replicas 1 \
    --max-replicas 3 \
    --scale-rule-name http \
    --scale-rule-http-concurrency 50

echo "Deployment to Azure Container Apps completed."
echo "Note: You need to replace placeholders (YOUR_POSTGRES_SERVER, etc.) with your actual values."