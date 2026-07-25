# Multi-Cloud Disaster Recovery Platform

A cloud-native disaster recovery platform that provides automated failover and failback capabilities between AWS (primary) and Azure (secondary) environments.

## Overview

This platform enables organizations to maintain business continuity by automatically detecting failures in their primary AWS environment and orchestrating failover to a secondary Azure environment, with automatic failback when the primary recovers.

## Features

- Automated failure detection using health checks from both cloud providers
- Orchestrated failover and failback processes
- Data synchronization between primary and secondary regions
- Traffic management via DNS updates
- Comprehensive monitoring and alerting
- RESTful API for management and integration
- Role-based access control
- Docker containerization for portability
- Infrastructure as Code with Terraform
- CI/CD pipeline with GitHub Actions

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

### Infrastructure
- **Containerization**: Docker
- **Orchestration**: Docker Compose (dev), Kubernetes (prod)
- **Infrastructure as Code**: Terraform
- **CI/CD**: GitHub Actions
- **Monitoring**: Prometheus, Grafana, CloudWatch, Azure Monitor
- **Logging**: ELK Stack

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

## API Documentation

Once the application is running, visit:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Project Structure

```
multi-cloud-dr-platform/
├── backend/                  # Backend (FastAPI) application
│   ├── app/                  # Application source
│   │   ├── api/              # API endpoints
│   │   ├── core/             # Core configuration
│   │   ├── models/           # Database models
│   │   ├── schemas/          # Pydantic schemas
│   │   ├── services/         # Business logic
│   │   └── db/               # Database configuration
│   ├── tests/                # Unit and integration tests
│   ├── Dockerfile            # Dockerfile for backend
│   └── requirements.txt      # Python dependencies
├── frontend/                 # Frontend (React) application
│   ├── public/               # Static assets
│   │   └── index.html        # HTML template
│   ├── src/                  # Source code
│   │   ├── components/       # Reusable components
│   │   ├── pages/            # Page components
│   │   ├── services/         # API service calls
│   │   ├── utils/            # Utility functions
│   │   ├── App.tsx           # Main app component
│   │   └── index.tsx         # Entry point
│   ├── Dockerfile            # Dockerfile for frontend
│   ├── package.json          # Node.js dependencies
│   └── tsconfig.json         # TypeScript configuration
├── docker-compose.yml        # Docker Compose configuration
├── .dockerignore             # Docker ignore file
└── README.md                 # This file
```

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Contact

Gowsik Rangarajan - gowsik@gmail.com

Project Link: <https://github.com/gowsik2315/multi-cloud-dr-platform>
