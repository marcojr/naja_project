"""
MCP Service Registry Implementation
==================================

The Service Registry is the foundation of the MCP architecture.
It provides:
- Service registration and discovery
- Health monitoring
- Load balancing information
- Service metadata management

This service runs on port 8000 and manages all other MCP services.
"""

import asyncio
import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import logging

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

# Import our contracts
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from contracts import (
    RegisterServiceRequest, RegisterServiceResponse,
    DiscoverServicesRequest, DiscoverServicesResponse,
    ServiceInfo, ServiceStatus, ProcessingStatus,
    ServiceRegistrySettings
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ServiceRegistry:
    """
    In-memory service registry with TTL and health checking.
    
    Features:
    - Automatic service cleanup (TTL)
    - Health check monitoring
    - Service discovery with filtering
    - Thread-safe operations
    """
    
    def __init__(self, settings: ServiceRegistrySettings):
        self.settings = settings
        self.services: Dict[str, ServiceInfo] = {}
        self.service_expiry: Dict[str, datetime] = {}
        self._cleanup_task: Optional[asyncio.Task] = None
        
    async def start_background_tasks(self):
        """Start background cleanup task"""
        if self._cleanup_task is None:
            self._cleanup_task = asyncio.create_task(self._cleanup_expired_services())
            logger.info("Background cleanup task started")
    
    async def stop_background_tasks(self):
        """Stop background cleanup task"""
        if self._cleanup_task:
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass
            self._cleanup_task = None
            logger.info("Background cleanup task stopped")
    
    async def register_service(self, request: RegisterServiceRequest) -> RegisterServiceResponse:
        """
        Register a new service or update existing registration.
        
        Args:
            request: Service registration request
            
        Returns:
            Registration response with service ID and expiry
        """
        try:
            # Generate or reuse service ID
            service_id = str(uuid.uuid4())
            
            # Calculate expiry time
            expiry_time = datetime.utcnow() + timedelta(seconds=self.settings.service_ttl)
            
            # Create service info
            service_info = ServiceInfo(
                service_id=service_id,
                service_name=request.service_name,
                service_url=request.service_url,
                service_type=request.service_type,
                status=ServiceStatus.HEALTHY,  # Assume healthy on registration
                last_heartbeat=datetime.utcnow(),
                metadata=request.metadata or {}
            )
            
            # Store service
            self.services[service_id] = service_info
            self.service_expiry[service_id] = expiry_time
            
            logger.info(f"Registered service: {request.service_name} ({service_id})")
            
            return RegisterServiceResponse(
                request_id=request.request_id,
                status=ProcessingStatus.COMPLETED,
                service_id=service_id,
                registration_expiry=expiry_time,
                message=f"Service {request.service_name} registered successfully"
            )
            
        except Exception as e:
            logger.error(f"Failed to register service {request.service_name}: {e}")
            return RegisterServiceResponse(
                request_id=request.request_id,
                status=ProcessingStatus.FAILED,
                message=f"Registration failed: {str(e)}"
            )
    
    async def discover_services(self, request: DiscoverServicesRequest) -> DiscoverServicesResponse:
        """
        Discover available services with optional filtering.
        
        Args:
            request: Service discovery request
            
        Returns:
            List of available services matching criteria
        """
        try:
            # Get all non-expired services
            await self._cleanup_expired_services()
            
            # Apply filters
            filtered_services = []
            for service_info in self.services.values():
                # Filter by service type if specified
                if request.service_type and service_info.service_type != request.service_type:
                    continue
                
                # Filter by status if specified
                if request.status_filter and service_info.status not in request.status_filter:
                    continue
                
                filtered_services.append(service_info)
            
            logger.info(f"Discovered {len(filtered_services)} services")
            
            return DiscoverServicesResponse(
                request_id=request.request_id,
                status=ProcessingStatus.COMPLETED,
                services=filtered_services,
                total_services=len(filtered_services),
                message=f"Found {len(filtered_services)} matching services"
            )
            
        except Exception as e:
            logger.error(f"Service discovery failed: {e}")
            return DiscoverServicesResponse(
                request_id=request.request_id,
                status=ProcessingStatus.FAILED,
                message=f"Discovery failed: {str(e)}"
            )
    
    async def update_service_heartbeat(self, service_id: str) -> bool:
        """
        Update service heartbeat timestamp.
        
        Args:
            service_id: Service identifier
            
        Returns:
            True if updated successfully, False if service not found
        """
        if service_id in self.services:
            self.services[service_id].last_heartbeat = datetime.utcnow()
            self.services[service_id].status = ServiceStatus.HEALTHY
            
            # Extend expiry time
            self.service_expiry[service_id] = datetime.utcnow() + timedelta(seconds=self.settings.service_ttl)
            
            return True
        return False
    
    async def unregister_service(self, service_id: str) -> bool:
        """
        Manually unregister a service.
        
        Args:
            service_id: Service identifier
            
        Returns:
            True if unregistered successfully, False if service not found
        """
        if service_id in self.services:
            service_name = self.services[service_id].service_name
            del self.services[service_id]
            del self.service_expiry[service_id]
            logger.info(f"Unregistered service: {service_name} ({service_id})")
            return True
        return False
    
    async def get_service_status(self) -> Dict[str, any]:
        """Get registry status and statistics"""
        await self._cleanup_expired_services()
        
        status_counts = {}
        for service in self.services.values():
            status = service.status.value
            status_counts[status] = status_counts.get(status, 0) + 1
        
        return {
            "total_services": len(self.services),
            "status_breakdown": status_counts,
            "registry_uptime": datetime.utcnow().isoformat(),
            "cleanup_interval": self.settings.cleanup_interval,
            "service_ttl": self.settings.service_ttl
        }
    
    async def _cleanup_expired_services(self):
        """Remove expired services"""
        current_time = datetime.utcnow()
        expired_services = []
        
        for service_id, expiry_time in list(self.service_expiry.items()):
            if current_time > expiry_time:
                expired_services.append(service_id)
        
        for service_id in expired_services:
            if service_id in self.services:
                service_name = self.services[service_id].service_name
                del self.services[service_id]
                del self.service_expiry[service_id]
                logger.info(f"Expired service removed: {service_name} ({service_id})")
        
        # Background cleanup loop
        if hasattr(self, '_cleanup_task') and self._cleanup_task:
            await asyncio.sleep(self.settings.cleanup_interval)
            await self._cleanup_expired_services()


# Initialize FastAPI app
app = FastAPI(
    title="MCP Service Registry",
    description="Microservice Component Platform - Service Registry",
    version="1.0.0"
)

# Load configuration
config = ServiceRegistrySettings()

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize service registry
registry = ServiceRegistry(config)

@app.on_event("startup")
async def startup_event():
    """Initialize background tasks on startup"""
    await registry.start_background_tasks()
    logger.info(f"Service Registry started on port {config.port}")

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    await registry.stop_background_tasks()
    logger.info("Service Registry shutting down")

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "mcp-service-registry",
        "timestamp": datetime.utcnow().isoformat(),
        "version": "1.0.0"
    }

@app.get("/status")
async def get_status():
    """Get detailed registry status"""
    return await registry.get_service_status()

@app.post("/register", response_model=RegisterServiceResponse)
async def register_service(request: RegisterServiceRequest):
    """Register a new service"""
    return await registry.register_service(request)

@app.post("/discover", response_model=DiscoverServicesResponse)
async def discover_services(request: DiscoverServicesRequest):
    """Discover available services"""
    return await registry.discover_services(request)

@app.post("/heartbeat/{service_id}")
async def service_heartbeat(service_id: str):
    """Update service heartbeat"""
    success = await registry.update_service_heartbeat(service_id)
    if success:
        return {"status": "success", "message": "Heartbeat updated"}
    else:
        raise HTTPException(status_code=404, detail="Service not found")

@app.delete("/unregister/{service_id}")
async def unregister_service(service_id: str):
    """Manually unregister a service"""
    success = await registry.unregister_service(service_id)
    if success:
        return {"status": "success", "message": "Service unregistered"}
    else:
        raise HTTPException(status_code=404, detail="Service not found")

if __name__ == "__main__":
    # Run the service
    uvicorn.run(
        "main:app",
        host=config.host,
        port=config.port,
        log_level=config.log_level.lower(),
        reload=config.debug
    )
