# Multi-Cloud Disaster Recovery Platform

A cloud-native disaster recovery platform that provides automated failover and failback capabilities between AWS (primary) and Azure (secondary) environments.

## Overview

This platform enables organizations to maintain business continuity by automatically detecting failures in their primary AWS environment and orchestrating failover to a secondary Azure environment, with automatic failback when the primary recovers.

## Features

- Automated failure detection using health checks from both cloud providers
- Orchestrated failover and failback processes
- Data synchronization between primary and secondary regions (to be implemented in later milestones)
- Traffic management via DNS updates (to be implemented in later milestones)
- Comprehensive monitoring and alerting
- RESTful API for management and integration
- Role-based access control
- Docker containerization for portability
- Support for multiple deployment environments: Docker Compose (development), AWS ECS Fargate (production), Azure Container Apps (production)

## Technology Stack

### Backend
- **Language**: Python 3.9
- **Framework**: FastAPI
- **Database**: PostgreSQL with SQLAlchemy ORM
- **Authentication**: JWT-based
- **API Documentation**: Auto-generated Swagger/OpenAPI

### Frontend
- **Framework**: React 17 with TypeScript
- **Build Tool**: Create React App
- **State Management**: React Context (planned migration to Redux)

### Infrastructure & Deployment
- **Containerization**: Docker
- **Orchestration**:
  - Development: Docker Compose
  - Production AWS: Amazon ECS Fargate
  - Production Azure: Azure Container Apps
- **Infrastructure as Code**: 
  - Development: Docker Compose
  - Production: Bash scripts (AWS and Azure) - to be replaced with Terraform in later milestones
- **CI/CD**: GitHub Actions (to be implemented)
- **Monitoring**: 
  - Application: Built-in health checking service
  - Infrastructure: CloudWatch (AWS), Azure Monitor (Azure)
- **Logging**: 
  - Application: Structured logging
  - Infrastructure: CloudWatch Logs (AWS), Azure Monitor Logs (Azure)

## Getting Started

### Prerequisites

- Docker and Docker Compose
- Node.js 14+ and npm
- Python 3.9+

### Installation

1. Clone the repository:
   ```
   git clone <repository-url>
   cd multi-cloud-dr-platform
   ```

2. Start the development environment:
   ```
   docker-compose up --build
   ```

3. Access the applications:
   - Backend API: http://localhost:8000
   - Frontend UI: http://localhost:3000
   - API Documentation: http://localhost:8000/docs

### Development

#### Backend
To run the backend outside of Docker:
```
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```

#### Frontend
To run the frontend outside of Docker:
```
cd frontend
npm install
npm start
```

## Architecture

### High-Level Architecture
```mermaid
graph TD
    subgraph "Development Environment"
        DockerCompose[Docker Compose] --> Backend[(Backend API)]
        DockerCompose --> Frontend[(Frontend UI)]
        DockerCompose --> Postgres[(PostgreSQL)]
    end

    subgraph "AWS Production"
        ELB[Elastic Load Balancer] --> ECS_Backend[ECS Service: Backend]
        ECS_Backend --> RDS[(Amazon RDS)]
        ECS_Backend --> CloudWatch[CloudWatch Logs]
        ECS_Backend --> ECS_Frontend[ECS Service: Frontend]
    end

    subgraph "Azure Production"
        Frontend_IP[Public IP] --> AC_App[Container App: Frontend]
        Backend_IP[Public IP] --> AC_App_Backend[Container App: Backend]
        AC_App_Backend --> Azure_SQL[(Azure SQL Database)]
        AC_App_Backend --> Azure_Monitor[Azure Monitor]
    end

    subgraph "Monitoring & Failover"
        Backend -->|Health Checks| Monitoring[Health Monitoring Service]
        Frontend -->|Health Checks| Monitoring
        Monitoring -->|Failover Logic| Failover[Failover Orchestration]
        Failover -->|Trigger| AWS_Cloud[AWS Services]
        Failover -->|Trigger| Azure_Cloud[Azure Services]
    end
```

### Data Flow
1. The **Health Monitoring Service** continuously performs health checks on both AWS and Azure endpoints.
2. Health check results are stored in the PostgreSQL database.
3. The **Failover Orchestration Service** evaluates the health status and triggers failover/failback based on configured policies.
4. In a production deployment, the orchestration service would integrate with cloud provider APIs to update traffic routing (e.g., AWS Route 53, Azure Traffic Manager).
5. The frontend communicates with the backend API to display status and receive updates.

## Environment Variables

The following environment variables can be configured:

| Variable | Description | Default |
|----------|-------------|---------|
| `POSTGRES_SERVER` | PostgreSQL server hostname | `localhost` |
| `POSTGRES_USER` | PostgreSQL username | `postgres` |
| `POSTGRES_PASSWORD` | PostgreSQL password | `postgres` |
| `POSTGRES_DB` | PostgreSQL database name | `dr_platform` |
| `POSTGRES_PORT` | PostgreSQL port | `5432` |
| `SIMULATION_MODE` | Enable simulation mode for health checks (use in development) | `false` |
| `SIMULATE_AWS_HEALTH` | Simulate AWS health status when in simulation mode | `true` |
| `SIMULATE_AZURE_HEALTH` | Simulate Azure health status when in simulation mode | `true` |
| `ENABLE_SIMULATION_ENDPOINTS` | Enable simulation health check endpoints | `false` |
| `AWS_SERVICE_URL` | URL of the AWS health endpoint | `http://localhost:8000/api/v1/monitoring/simulation/health?service=aws-primary` |
| `AZURE_SERVICE_URL` | URL of the Azure health endpoint | `http://localhost:8000/api/v1/monitoring/simulation/health?service=azure-secondary` |
| `HEALTH_CHECK_INTERVAL` | Interval between health checks in seconds | `30` |
| `HEALTH_CHECK_TIMEOUT` | Timeout for health check requests in seconds | `10` |
| `FAILURE_THRESHOLD` | Consecutive failures before marking unhealthy | `3` |
| `RECOVERY_THRESHOLD` | Consecutive successes before marking healthy | `2` |
| `EVALUATION_WINDOW_MINUTES` | Time window for failure evaluation | `5` |
| `BACKEND_CORS_ORIGINS` | List of allowed CORS origins (JSON array) | `[]` |

## Deployment

### Development (Docker Compose)
The `docker-compose.yml` file is configured for local development. It includes:
- Backend service (FastAPI)
- Frontend service (React)
- PostgreSQL database

To start:
```bash
docker-compose up --build
```

To stop:
```bash
docker-compose down
```

### Production - AWS (ECS Fargate)

#### Prerequisites
- AWS CLI installed and configured
- Docker installed
- An existing VPC with at least two private subnets
- An Amazon RDS PostgreSQL instance (or use the same as development for simplicity)

#### Steps
1. Clone the repository and navigate to the project root.
2. Make sure you have configured your AWS credentials (`aws configure`).
3. Edit the `scripts/deploy-aws.sh` script to replace the following placeholders:
   - `YOUR_VPC_ID`: Your VPC ID
   - `YOUR_SUBNET_ID1`: First subnet ID
   - `YOUR_SUBNET_ID2`: Second subnet ID
   - `ACCOUNT_ID`: Your AWS account ID (can be obtained with `aws sts get-caller-identity --query Account --output text`)
   - `YOUR_POSTGRES_ENDPOINT`: Your RDS endpoint
   - `YOUR_POSTGRES_PASSWORD`: Your RDS password
   - `YOUR_AWS_SERVICE_HEALTH_ENDPOINT`: The health check endpoint for your AWS deployment (if different)
   - `YOUR_AZURE_SERVICE_HEALTH_ENDPOINT`: The health check endpoint for your Azure deployment (if applicable)
4. Make the script executable: `chmod +x scripts/deploy-aws.sh`
5. Run the deployment script: `./scripts/deploy-aws.sh`

The script will:
- Build and push Docker images to Amazon ECR
- Create an ECS cluster
- Register task definitions for backend and frontend
- Create security groups
- Deploy services

### Production - Azure (Container Apps)

#### Prerequisites
- Azure CLI installed and logged in (`az login`)
- Docker installed
- An Azure subscription with permissions to create resources

#### Steps
1. Clone the repository and navigate to the project root.
2. Ensure you are logged into Azure CLI.
3. Edit the `scripts/deploy-azure.sh` script to replace the following placeholders:
   - `YOUR_POSTGRES_SERVER`: Your PostgreSQL server hostname
   - `YOUR_POSTGRES_PASSWORD`: Your PostgreSQL password
   - `YOUR_AWS_SERVICE_HEALTH_ENDPOINT`: The health check endpoint for your AWS deployment
   - `YOUR_AZURE_SERVICE_HEALTH_ENDPOINT`: The health check endpoint for your Azure deployment
4. Make the script executable: `chmod +x scripts/deploy-azure.sh`
5. Run the deployment script: `./scripts/deploy-azure.sh`

The script will:
- Create a resource group
- Create an Azure Container Registry (ACR)
- Build and push Docker images to ACR
- Create a Container Apps environment
- Deploy backend and frontend container apps

## Monitoring Integration

The monitoring service performs health checks on the configured endpoints for AWS and Azure.

### Development
In development mode (when `SIMULATION_MODE=true`), the health checker uses simulated endpoints:
- AWS: `http://localhost:8000/api/v1/monitoring/simulation/health?service=aws-primary`
- Azure: `http://localhost:8000/api/v1/monitoring/simulation/health?service=azure-secondary`

These endpoints return health status based on the `SIMULATE_AWS_HEALTH` and `SIMULATE_AZURE_HEALTH` environment variables.

### Production
In production (`SIMULATION_MODE=false`), the health checker performs actual HTTP GET requests to the URLs specified in:
- `AWS_SERVICE_URL`
- `AZURE_SERVICE_URL`

These should point to the health endpoints of your deployed applications (typically `/health` or similar).

## API Endpoints

### Health Monitoring
- `GET /monitoring/status` - Get health status for all monitored services
- `GET /monitoring/status/{service_name}` - Get health status for a specific service
- `GET /monitoring/history/{service_name}` - Get health check history for a service
- `GET /monitoring/metrics` - Get Prometheus metrics
- `GET /monitoring/stats` - Get monitoring statistics

### Simulation (only enabled when `ENABLE_SIMULATION_ENDPOINTS=true`)
- `GET /monitoring/simulation/health?service={service_name}` - Get simulated health for a service (only for `aws-primary` and `azure-secondary`)

### Failover/Failback
- `GET /failover/status` - Get current cloud status and active cloud
- `GET /failover/history` - Get failover event history
- `POST /failover/simulate/aws/down` - Simulate AWS failure (for testing)
- `POST /failover/simulate/aws/up` - Simulate AWS recovery (for testing)
- `POST /failover/simulate/azure/down` - Simulate Azure failure (for testing)
- `POST /failover/simulate/azure/up` - Simulate Azure recovery (for testing)
- `POST /failover/failover/manual` - Manually trigger failover between clouds
- `POST /failover/service/start` - Start the failover monitoring service
- `POST /failover/service/stop` - Stop the failover monitoring service

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Contact

Gowsik Rangarajan - gowsik@gmail.com

Project Link: <https://github.com/gowsik2315/multi-cloud-dr-platform>
