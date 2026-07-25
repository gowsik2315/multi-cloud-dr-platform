from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.api.v1.router import api_router
from app.services.monitoring_service import monitoring_service
from app.services.orchestration_service import orchestration_service
from app.services.orchestration_service import orchestration_service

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
    await monitoring_service.start()
    await orchestration_service.start()


@app.on_event("shutdown")
async def shutdown_event():
    """Stop services when the application shuts down"""
    await orchestration_service.stop()
    await monitoring_service.stop()


@app.get("/")
async def root():
    return {"message": "Multi-Cloud Disaster Recovery Platform API"}


@app.get("/health")
async def health_check():
    return {"status": "healthy"}
