import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.api.v1.router import api_router
from app.services.monitoring_service import monitoring_service
from app.services.orchestration_service import orchestration_service
from app.services.cloud_failover_service import cloud_failover_service
from app.schemas.monitoring import MonitoredServiceCreate
import logging

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="Multi-Cloud Disaster Recovery Platform API",
    openapi_url=f"{settings.API_V1_STR}/openapi.json"
)

# Set all CORS enabled origins
if settings.BACKEND_CORS_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[str(origin) for origin in settings.BACKEND_CORS_ORIGINS],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

app.include_router(api_router, prefix=settings.API_V1_STR)


@app.on_event("startup")
async def startup_event():
    """Start services when the application starts"""
    # Ensure the monitored services for AWS and Azure exist with the correct URLs
    await setup_monitored_services()

    await monitoring_service.start()
    await orchestration_service.start()
    await cloud_failover_service.start()


async def setup_monitored_services():
    """Ensure the AWS and Azure monitored services exist and have the correct URLs from environment variables"""
    logger = logging.getLogger(__name__)
    try:
        # Set up AWS primary service
        aws_service = await monitoring_service.get_service_by_name("aws-primary")
        if aws_service:
            # Update URL if it has changed
            if str(aws_service.url) != settings.AWS_SERVICE_URL:
                await monitoring_service.update_service(
                    aws_service.id,
                    {"url": settings.AWS_SERVICE_URL}
                )
        else:
            # Create the service
            await monitoring_service.add_service(
                MonitoredServiceCreate(
                    name="aws-primary",
                    url=settings.AWS_SERVICE_URL,
                    description="AWS Primary Cloud Endpoint",
                    interval_seconds=settings.HEALTH_CHECK_INTERVAL,
                    timeout_seconds=10,
                    failure_threshold=3,
                    recovery_threshold=2,
                    is_active=True
                )
            )

        # Set up Azure secondary service
        azure_service = await monitoring_service.get_service_by_name("azure-secondary")
        if azure_service:
            # Update URL if it has changed
            if str(azure_service.url) != settings.AZURE_SERVICE_URL:
                await monitoring_service.update_service(
                    azure_service.id,
                    {"url": settings.AZURE_SERVICE_URL}
                )
        else:
            # Create the service
            await monitoring_service.add_service(
                MonitoredServiceCreate(
                    name="azure-secondary",
                    url=settings.AZURE_SERVICE_URL,
                    description="Azure Secondary Cloud Endpoint",
                    interval_seconds=settings.HEALTH_CHECK_INTERVAL,
                    timeout_seconds=10,
                    failure_threshold=3,
                    recovery_threshold=2,
                    is_active=True
                )
            )
    except Exception as e:
        logger.error(f"Error setting up monitored services: {e}")
        # We don't want to crash the application if this fails, but we should log it


@app.on_event("shutdown")
async def shutdown_event():
    """Stop services when the application shuts down"""
    await cloud_failover_service.stop()
    await orchestration_service.stop()
    await monitoring_service.stop()


@app.get("/")
async def root():
    return {"message": "Multi-Cloud Disaster Recovery Platform API"}


@app.get("/health")
async def health_check():
    return {"status": "healthy"}
