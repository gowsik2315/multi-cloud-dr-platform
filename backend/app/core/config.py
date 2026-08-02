from pydantic_settings import BaseSettings
from pydantic import PostgresDsn, AnyHttpUrl
from typing import List, Union
import secrets


class Settings(BaseSettings):
    PROJECT_NAME: str = "Multi-Cloud Disaster Recovery Platform"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"

    # Security
    SECRET_KEY: str = secrets.token_urlsafe(32)
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 8  # 8 days

    # Database
    POSTGRES_SERVER: str = "localhost"
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = "postgres"
    POSTGRES_DB: str = "dr_platform"
    POSTGRES_PORT: str = "5432"

    @property
    def SQLALCHEMY_DATABASE_URI(self) -> PostgresDsn:
        return PostgresDsn.build(
            scheme="postgresql",
            username=self.POSTGRES_USER,
            password=self.POSTGRES_PASSWORD,
            host=self.POSTGRES_SERVER,
            port=int(self.POSTGRES_PORT),
            path=f"/{self.POSTGRES_DB or ''}",
        )

    # Monitoring
    HEALTH_CHECK_INTERVAL: int = 30  # seconds
    FAILURE_THRESHOLD: int = 3  # consecutive failures before marking unhealthy
    EVALUATION_WINDOW_MINUTES: int = 5  # time window for failure evaluation
    HEALTH_CHECK_TIMEOUT: int = 10  # seconds for HTTP health check timeout

    # Simulation
    SIMULATION_MODE: bool = False
    SIMULATE_AWS_HEALTH: bool = True
    SIMULATE_AZURE_HEALTH: bool = True
    ENABLE_SIMULATION_ENDPOINTS: bool = False

    # Service URLs
    AWS_SERVICE_URL: str = "http://localhost:8000/api/v1/monitoring/simulation/health?service=aws-primary"
    AZURE_SERVICE_URL: str = "http://localhost:8000/api/v1/monitoring/simulation/health?service=azure-secondary"

    # CORS
    BACKEND_CORS_ORIGINS: List[AnyHttpUrl] = []

    model_config = {
        "case_sensitive": True,
        "env_file": ".env"
    }


settings = Settings()
