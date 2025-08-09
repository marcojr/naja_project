"""
API Gateway Service - MCP System
Central orchestration hub for all MCP services
"""
import logging
import asyncio
import json
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union
from contextlib import asynccontextmanager
import httpx
from fastapi import FastAPI, HTTPException, BackgroundTasks, Query, Body
from fastapi.middleware.cors import CORSMiddleware

# Import MCP contracts
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from contracts.data_types import BusinessDataType, DataMetadata
from contracts.service_interfaces import (
    ProcessDataRequest, ProcessDataResponse, IndexDataRequest, IndexDataResponse,
    SearchDataRequest, ServiceRegistration, ServiceStatus, ProcessingStatus, ServiceType,
    BaseRequest, BaseResponse
)
from contracts.settings import APIGatewaySettings

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Define Gateway-specific request/response models
class BusinessWorkflowRequest(BaseRequest):
    """Complete business workflow request"""
    raw_data: Dict[str, Any]
    data_type: BusinessDataType
    workflow_options: Optional[Dict[str, Any]] = None
    include_quality_check: bool = True
    include_summarization: bool = True
    include_indexing: bool = True
    summary_type: str = "executive"

class BusinessWorkflowResponse(BaseResponse):
    """Complete business workflow response"""
    workflow_id: str
    steps_completed: List[str] = []
    steps_failed: List[str] = []
    
    # Step results
    processing_result: Optional[Dict[str, Any]] = None
    quality_result: Optional[Dict[str, Any]] = None
    summarization_result: Optional[Dict[str, Any]] = None
    indexing_result: Optional[Dict[str, Any]] = None
    
    # Overall workflow metadata
    total_processing_time_ms: Optional[int] = None
    success_rate: Optional[float] = None
    final_data: Optional[Dict[str, Any]] = None

class ServiceDiscovery:
    """Service discovery and health monitoring"""
    
    def __init__(self, registry_host: str, registry_port: int):
        self.registry_host = registry_host
        self.registry_port = registry_port
        self.service_cache: Dict[str, Dict[str, Any]] = {}
        self.last_discovery = None
        self.cache_ttl = 60  # 60 seconds
    
    async def discover_services(self, force_refresh: bool = False) -> Dict[str, Dict[str, Any]]:
        """Discover available services from registry"""
        now = time.time()
        
        # Use cache if recent and not forcing refresh
        if (not force_refresh and self.last_discovery and 
            (now - self.last_discovery) < self.cache_ttl and self.service_cache):
            return self.service_cache
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"http://{self.registry_host}:{self.registry_port}/discover",
                    timeout=10.0
                )
                
                if response.status_code == 200:
                    data = response.json()
                    services = data.get("services", [])
                    
                    # Update cache
                    self.service_cache = {}
                    for service in services:
                        service_type = service.get("service_type", "unknown")
                        self.service_cache[service_type] = service
                    
                    self.last_discovery = now
                    logger.info(f"Discovered {len(self.service_cache)} services")
                    return self.service_cache
                    
        except Exception as e:
            logger.warning(f"Service discovery failed: {e}")
        
        return self.service_cache
    
    async def get_service_endpoint(self, service_type: str, endpoint: str = None) -> Optional[str]:
        """Get endpoint URL for a specific service"""
        services = await self.discover_services()
        service = services.get(service_type)
        
        if not service:
            return None
        
        if endpoint:
            endpoints = service.get("endpoints", {})
            return endpoints.get(endpoint)
        else:
            # Return base URL
            return f"http://{service.get('host', 'localhost')}:{service.get('port', 8000)}"

class BusinessWorkflowOrchestrator:
    """Orchestrates complete business data workflows"""
    
    def __init__(self, service_discovery: ServiceDiscovery):
        self.service_discovery = service_discovery
        self.workflow_history: Dict[str, Any] = {}
        
        # Workflow step configurations
        self.step_timeouts = {
            "data_processing": 30.0,
            "quality_evaluation": 20.0,
            "summarization": 15.0,
            "indexing": 25.0
        }
    
    async def _call_service(self, service_type: str, endpoint: str, 
                          payload: Dict[str, Any], timeout: float = 30.0) -> Optional[Dict[str, Any]]:
        """Generic service call with error handling"""
        try:
            service_url = await self.service_discovery.get_service_endpoint(service_type, endpoint)
            if not service_url:
                logger.error(f"Service {service_type} not available")
                return None
            
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    service_url,
                    json=payload,
                    timeout=timeout
                )
                
                if response.status_code == 200:
                    return response.json()
                else:
                    logger.error(f"Service {service_type} returned {response.status_code}")
                    return None
                    
        except Exception as e:
            logger.error(f"Error calling {service_type}: {e}")
            return None
    
    async def _process_data(self, raw_data: Dict[str, Any], data_type: BusinessDataType, 
                          request_id: str) -> Optional[Dict[str, Any]]:
        """Step 1: Data Processing"""
        metadata = DataMetadata(
            data_type=data_type,
            source="api_gateway",
            version="1.0"
        )
        
        payload = {
            "request_id": f"{request_id}_process",
            "metadata": metadata.model_dump(),
            "content": raw_data
        }
        
        result = await self._call_service(
            ServiceType.DATA_PROCESSING.value,
            "process",
            payload,
            self.step_timeouts["data_processing"]
        )
        
        return result
    
    async def _evaluate_quality(self, data: Dict[str, Any], data_type: BusinessDataType, 
                              request_id: str, strict_mode: bool = False) -> Optional[Dict[str, Any]]:
        """Step 2: Quality Evaluation"""
        payload = {
            "request_id": f"{request_id}_quality",
            "content": data,
            "data_type": data_type.value,
            "evaluation_criteria": None,
            "strict_mode": strict_mode
        }
        
        result = await self._call_service(
            ServiceType.QUALITY_EVALUATION.value,
            "evaluate",
            payload,
            self.step_timeouts["quality_evaluation"]
        )
        
        return result
    
    async def _generate_summary(self, data: Dict[str, Any], data_type: BusinessDataType, 
                              request_id: str, summary_type: str = "executive") -> Optional[Dict[str, Any]]:
        """Step 3: Summarization"""
        payload = {
            "request_id": f"{request_id}_summary",
            "content": data,
            "data_type": data_type.value,
            "summary_type": summary_type,
            "max_length": 300
        }
        
        result = await self._call_service(
            ServiceType.LLM_SUMMARIZATION.value,
            "summarize",
            payload,
            self.step_timeouts["summarization"]
        )
        
        return result
    
    async def _index_data(self, data: Dict[str, Any], data_type: BusinessDataType, 
                        request_id: str) -> Optional[Dict[str, Any]]:
        """Step 4: Data Indexing"""
        metadata = DataMetadata(
            data_type=data_type,
            source="api_gateway",
            version="1.0"
        )
        
        payload = {
            "request_id": f"{request_id}_index",
            "metadata": metadata.model_dump(),
            "content": data
        }
        
        result = await self._call_service(
            ServiceType.RAG_CONTEXT.value,
            "index",
            payload,
            self.step_timeouts["indexing"]
        )
        
        return result
    
    async def execute_workflow(self, request: BusinessWorkflowRequest) -> BusinessWorkflowResponse:
        """Execute complete business workflow"""
        workflow_id = f"workflow_{request.request_id}"
        start_time = time.time()
        
        try:
            logger.info(f"Starting business workflow: {workflow_id}")
            
            # Initialize workflow tracking
            self.workflow_history[workflow_id] = {
                "start_time": datetime.now(),
                "data_type": request.data_type,
                "status": ProcessingStatus.PROCESSING,
                "steps": []
            }
            
            response = BusinessWorkflowResponse(
                request_id=request.request_id,
                workflow_id=workflow_id,
                status=ProcessingStatus.PROCESSING
            )
            
            current_data = request.raw_data.copy()
            
            # Step 1: Data Processing
            if True:  # Always process data
                logger.info(f"Workflow {workflow_id}: Starting data processing")
                processing_result = await self._process_data(
                    current_data, request.data_type, request.request_id
                )
                
                if processing_result and processing_result.get("status") == "completed":
                    response.steps_completed.append("data_processing")
                    response.processing_result = processing_result
                    current_data = processing_result.get("processed_data", current_data)
                    logger.info(f"Workflow {workflow_id}: Data processing completed")
                else:
                    response.steps_failed.append("data_processing")
                    logger.error(f"Workflow {workflow_id}: Data processing failed")
            
            # Step 2: Quality Evaluation
            if request.include_quality_check:
                logger.info(f"Workflow {workflow_id}: Starting quality evaluation")
                quality_result = await self._evaluate_quality(
                    current_data, request.data_type, request.request_id
                )
                
                if quality_result and quality_result.get("status") == "completed":
                    response.steps_completed.append("quality_evaluation")
                    response.quality_result = quality_result
                    logger.info(f"Workflow {workflow_id}: Quality evaluation completed - Grade: {quality_result.get('quality_grade', 'N/A')}")
                else:
                    response.steps_failed.append("quality_evaluation")
                    logger.error(f"Workflow {workflow_id}: Quality evaluation failed")
            
            # Step 3: Summarization
            if request.include_summarization:
                logger.info(f"Workflow {workflow_id}: Starting summarization")
                summary_result = await self._generate_summary(
                    current_data, request.data_type, request.request_id, request.summary_type
                )
                
                if summary_result and summary_result.get("status") == "completed":
                    response.steps_completed.append("summarization")
                    response.summarization_result = summary_result
                    logger.info(f"Workflow {workflow_id}: Summarization completed")
                else:
                    response.steps_failed.append("summarization")
                    logger.error(f"Workflow {workflow_id}: Summarization failed")
            
            # Step 4: Data Indexing
            if request.include_indexing:
                logger.info(f"Workflow {workflow_id}: Starting data indexing")
                indexing_result = await self._index_data(
                    current_data, request.data_type, request.request_id
                )
                
                if indexing_result and indexing_result.get("status") == "completed":
                    response.steps_completed.append("indexing")
                    response.indexing_result = indexing_result
                    logger.info(f"Workflow {workflow_id}: Data indexing completed")
                else:
                    response.steps_failed.append("indexing")
                    logger.error(f"Workflow {workflow_id}: Data indexing failed")
            
            # Calculate final metrics
            total_steps = len(response.steps_completed) + len(response.steps_failed)
            response.success_rate = len(response.steps_completed) / total_steps if total_steps > 0 else 0
            response.total_processing_time_ms = int((time.time() - start_time) * 1000)
            response.final_data = current_data
            
            # Determine overall status
            if len(response.steps_failed) == 0:
                response.status = ProcessingStatus.COMPLETED
            elif len(response.steps_completed) > 0:
                response.status = ProcessingStatus.COMPLETED  # Partial success
                response.message = f"Workflow completed with {len(response.steps_failed)} failed steps"
            else:
                response.status = ProcessingStatus.FAILED
                response.message = "All workflow steps failed"
            
            # Update workflow history
            self.workflow_history[workflow_id].update({
                "end_time": datetime.now(),
                "status": response.status,
                "steps_completed": response.steps_completed,
                "steps_failed": response.steps_failed,
                "success_rate": response.success_rate
            })
            
            logger.info(f"Workflow {workflow_id} completed - Success rate: {response.success_rate:.1%}")
            return response
            
        except Exception as e:
            error_msg = str(e)
            logger.error(f"Workflow {workflow_id} failed: {error_msg}")
            
            # Update history with error
            if workflow_id in self.workflow_history:
                self.workflow_history[workflow_id].update({
                    "end_time": datetime.now(),
                    "status": ProcessingStatus.FAILED,
                    "error": error_msg
                })
            
            return BusinessWorkflowResponse(
                request_id=request.request_id,
                workflow_id=workflow_id,
                status=ProcessingStatus.FAILED,
                message=error_msg,
                total_processing_time_ms=int((time.time() - start_time) * 1000)
            )

# Global components
settings = APIGatewaySettings()

# Parse registry URL to get host and port  
from urllib.parse import urlparse
registry_url = urlparse(settings.registry_url)
registry_host = registry_url.hostname or "localhost"
registry_port = registry_url.port or 8000

service_discovery = ServiceDiscovery(registry_host, registry_port)
orchestrator = BusinessWorkflowOrchestrator(service_discovery)

# Service registration with Service Registry
async def register_with_service_registry():
    """Register this service with the Service Registry"""
    registration = ServiceRegistration(
        service_id=f"api-gateway-{settings.port}",
        service_type=ServiceType.API_GATEWAY,
        host=settings.host,
        port=settings.port,
        endpoints={
            "workflow": f"http://{settings.host}:{settings.port}/workflow",
            "process": f"http://{settings.host}:{settings.port}/process",
            "search": f"http://{settings.host}:{settings.port}/search",
            "health": f"http://{settings.host}:{settings.port}/health",
            "status": f"http://{settings.host}:{settings.port}/status"
        },
        metadata={
            "version": "1.0.0",
            "supported_data_types": [dt.value for dt in BusinessDataType],
            "workflow_capabilities": ["data_processing", "quality_evaluation", "summarization", "indexing"],
            "orchestration_engine": True
        }
    )
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"http://{registry_host}:{registry_port}/register",
                json=registration.model_dump(),
                timeout=30.0
            )
            if response.status_code == 200:
                logger.info("Successfully registered with Service Registry")
            else:
                logger.warning(f"Failed to register with Service Registry: {response.status_code}")
    except Exception as e:
        logger.error(f"Error registering with Service Registry: {e}")

async def send_heartbeat():
    """Send periodic heartbeat to Service Registry"""
    while True:
        try:
            async with httpx.AsyncClient() as client:
                await client.post(
                    f"http://{registry_host}:{registry_port}/heartbeat",
                    json={"service_id": f"api-gateway-{settings.port}"},
                    timeout=10.0
                )
        except Exception as e:
            logger.warning(f"Heartbeat failed: {e}")
        
        await asyncio.sleep(30)  # Send heartbeat every 30 seconds

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan management"""
    # Startup
    logger.info("Starting API Gateway Service...")
    await register_with_service_registry()
    
    # Start heartbeat task
    heartbeat_task = asyncio.create_task(send_heartbeat())
    
    # Initial service discovery
    await service_discovery.discover_services(force_refresh=True)
    
    yield
    
    # Shutdown
    logger.info("Shutting down API Gateway Service...")
    heartbeat_task.cancel()
    try:
        await heartbeat_task
    except asyncio.CancelledError:
        pass

# FastAPI application
app = FastAPI(
    title="API Gateway Service",
    description="MCP API Gateway for business workflow orchestration",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/workflow", response_model=BusinessWorkflowResponse)
async def execute_business_workflow(request: BusinessWorkflowRequest):
    """Execute complete business data workflow"""
    return await orchestrator.execute_workflow(request)

@app.post("/process")
async def process_data_only(
    data: Dict[str, Any] = Body(...),
    data_type: BusinessDataType = Query(...),
    request_id: Optional[str] = Query(None)
):
    """Process data only (skip other workflow steps)"""
    if not request_id:
        import uuid
        request_id = str(uuid.uuid4())
    
    workflow_request = BusinessWorkflowRequest(
        request_id=request_id,
        raw_data=data,
        data_type=data_type,
        include_quality_check=False,
        include_summarization=False,
        include_indexing=False
    )
    
    result = await orchestrator.execute_workflow(workflow_request)
    return result.processing_result

@app.post("/search")
async def search_indexed_data(
    query: str = Query(...),
    data_types: Optional[List[BusinessDataType]] = Query(None),
    limit: int = Query(10, ge=1, le=100)
):
    """Search indexed data across RAG context"""
    try:
        search_url = await service_discovery.get_service_endpoint(
            ServiceType.RAG_CONTEXT.value, "search"
        )
        
        if not search_url:
            raise HTTPException(status_code=503, detail="RAG Context service unavailable")
        
        import uuid
        payload = {
            "request_id": str(uuid.uuid4()),
            "query": query,
            "data_types": [dt.value for dt in data_types] if data_types else None,
            "limit": limit,
            "similarity_threshold": 0.1
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(search_url, json=payload, timeout=30.0)
            
            if response.status_code == 200:
                return response.json()
            else:
                raise HTTPException(status_code=response.status_code, detail="Search failed")
                
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Search error: {str(e)}")

@app.get("/services")
async def get_available_services():
    """Get all available services and their status"""
    services = await service_discovery.discover_services(force_refresh=True)
    return {
        "services": services,
        "total_services": len(services),
        "service_types": list(services.keys()),
        "last_discovery": service_discovery.last_discovery
    }

@app.get("/workflows/{workflow_id}")
async def get_workflow_status(workflow_id: str):
    """Get status of a specific workflow"""
    if workflow_id not in orchestrator.workflow_history:
        raise HTTPException(status_code=404, detail="Workflow not found")
    
    return orchestrator.workflow_history[workflow_id]

@app.get("/workflows")
async def get_all_workflows():
    """Get all workflow history"""
    return {
        "total_workflows": len(orchestrator.workflow_history),
        "workflows": orchestrator.workflow_history
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    # Check service dependencies
    services = await service_discovery.discover_services()
    service_health = {
        "total_services": len(services),
        "available_services": list(services.keys()),
        "service_discovery": "healthy" if services else "degraded"
    }
    
    return {
        "status": "healthy",
        "service": "api-gateway",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0",
        "dependencies": service_health
    }

@app.get("/status")
async def get_status():
    """Get gateway status and statistics"""
    total_workflows = len(orchestrator.workflow_history)
    completed = sum(1 for w in orchestrator.workflow_history.values() 
                   if w.get("status") == ProcessingStatus.COMPLETED)
    failed = sum(1 for w in orchestrator.workflow_history.values() 
                if w.get("status") == ProcessingStatus.FAILED)
    
    # Calculate average success rate
    success_rates = [w.get("success_rate", 0) for w in orchestrator.workflow_history.values() 
                    if w.get("success_rate") is not None]
    avg_success_rate = sum(success_rates) / len(success_rates) if success_rates else 0
    
    # Get service status
    services = await service_discovery.discover_services()
    
    return {
        "service": "api-gateway",
        "status": ServiceStatus.HEALTHY,
        "statistics": {
            "total_workflows": total_workflows,
            "completed_workflows": completed,
            "failed_workflows": failed,
            "workflow_success_rate": completed / total_workflows if total_workflows > 0 else 0,
            "average_step_success_rate": avg_success_rate,
            "available_services": len(services)
        },
        "connected_services": list(services.keys()),
        "workflow_capabilities": ["data_processing", "quality_evaluation", "summarization", "indexing"],
        "uptime": datetime.now().isoformat(),
        "memory_usage": len(str(orchestrator.workflow_history))
    }

if __name__ == "__main__":
    import uvicorn
    
    logger.info(f"Starting API Gateway Service on {settings.host}:{settings.port}")
    uvicorn.run(
        app,
        host=settings.host,
        port=settings.port,
        log_level="info"
    )
