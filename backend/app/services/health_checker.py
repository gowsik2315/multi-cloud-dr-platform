import asyncio
import httpx
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime
import time

from app.core.config import settings
from app.models.health import MonitoredService
from app.schemas.monitoring import HealthCheckCreate
from app.crud import monitoring

logger = logging.getLogger(__name__)


class HealthChecker:
    """Service for performing health checks on endpoints"""
    
    def __init__(self):
        self.client = None
        self._semaphore = asyncio.Semaphore(10)  # Limit concurrent requests
    
    async def __aenter__(self):
        self.client = httpx.AsyncClient(
            timeout=httpx.Timeout(
                connect=5.0,
                read=settings.HEALTH_CHECK_TIMEOUT,
                write=5.0,
                pool=5.0
            ),
            limits=httpx.Limits(max_keepalive_connections=5, max_connections=10)
        )
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.client:
            await self.client.aclose()
    
    async def check_endpoint(self, service_name: str, url: str) -> dict:
        """
        Perform a health check on a single endpoint

        Args:
            service_name: Name of the service being checked
            url: URL to check

        Returns:
            Dictionary with health check results
        """
        # If simulation mode is enabled and this is one of our cloud services, use simulation
        if settings.SIMULATION_MODE and service_name in ["aws-primary", "azure-secondary"]:
            return self._simulate_health_check(service_name)

        # Use semaphore to limit concurrent requests
        async with self._semaphore:
            start_time = time.time()
            status_code = None
            response_time_ms = None
            is_healthy = False
            error_message = None

            try:
                response = await self.client.get(url)
                status_code = response.status_code
                response_time_ms = (time.time() - start_time) * 1000  # Convert to milliseconds

                # Consider 2xx status codes as healthy
                is_healthy = 200 <= status_code < 300

                if not is_healthy:
                    error_message = f"HTTP {status_code}: {response.reason_phrase}"

            except httpx.TimeoutException:
                error_message = "Request timeout"
                response_time_ms = settings.HEALTH_CHECK_TIMEOUT * 1000
            except httpx.RequestError as e:
                error_message = f"Request error: {str(e)}"
            except Exception as e:
                error_message = f"Unexpected error: {str(e)}"
                logger.exception(f"Unexpected error during health check of {service_name}")

            return {
                "service_name": service_name,
                "endpoint_url": url,
                "status_code": status_code,
                "response_time_ms": round(response_time_ms, 2) if response_time_ms else None,
                "is_healthy": is_healthy,
                "error_message": error_message,
                "checked_at": datetime.utcnow()
            }

    def _simulate_health_check(self, service_name: str) -> dict:
        """
        Generate a simulated health check result for the given service.

        Args:
            service_name: Name of the service (must be "aws-primary" or "azure-secondary")

        Returns:
            Dictionary with simulated health check results
        """
        # Determine health status based on simulation flags
        if service_name == "aws-primary":
            is_healthy = settings.SIMULATE_AWS_HEALTH
        else:  # azure-secondary
            is_healthy = settings.SIMULATE_AZURE_HEALTH

        # Simulate a response time
        import random
        response_time_ms = random.uniform(50.0, 200.0) if is_healthy else random.uniform(500.0, 2000.0)

        # Simulate status code
        status_code = 200 if is_healthy else 503

        # Simulate error message if not healthy
        error_message = None if is_healthy else "Simulated failure"

        return {
            "service_name": service_name,
            "endpoint_url": url,  # Note: we still pass the URL that was passed in, but it's not used in simulation
            "status_code": status_code,
            "response_time_ms": round(response_time_ms, 2),
            "is_healthy": is_healthy,
            "error_message": error_message,
            "checked_at": datetime.utcnow()
        }
    
    async def check_multiple_endpoints(
        self, 
        endpoints: Dict[str, str]
    ) -> List[dict]:
        """
        Perform health checks on multiple endpoints concurrently
        
        Args:
            endpoints: Dictionary mapping service names to URLs
            
        Returns:
            List of health check result dictionaries
        """
        async with self:
            tasks = [
                self.check_endpoint(service_name, url) 
                for service_name, url in endpoints.items()
            ]
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Handle any exceptions that occurred
            health_checks = []
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    service_name = list(endpoints.keys())[i]
                    endpoint_url = endpoints[service_name]
                    logger.error(f"Health check failed for {service_name}: {result}")
                    # Create a failed health check result
                    health_checks.append({
                        "service_name": service_name,
                        "endpoint_url": endpoint_url,
                        "status_code": None,
                        "response_time_ms": None,
                        "is_healthy": False,
                        "error_message": f"Health check task failed: {str(result)}",
                        "checked_at": datetime.utcnow()
                    })
                else:
                    health_checks.append(result)
            
            return health_checks


# Global instance
health_checker = HealthChecker()
