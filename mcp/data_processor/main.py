"""
Data Processor Service - MCP System
Handles data ingestion, validation, normalization and preparation
"""
import logging
import asyncio
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from contextlib import asynccontextmanager
import httpx
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware

# Import MCP contracts
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from contracts.data_types import BusinessDataType
from contracts.service_interfaces import (
    ProcessDataRequest, ProcessDataResponse, ServiceRegistration,
    ServiceStatus, ProcessingStatus, ServiceType
)
from contracts.settings import DataProcessorSettings

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DataProcessor:
    """Core Data Processor with business rules and validation"""
    
    def __init__(self):
        self.processing_history: Dict[str, Any] = {}
        self.validation_rules: Dict[BusinessDataType, Dict] = {
            BusinessDataType.SALES_SUMMARY: {
                "required_fields": ["period", "total_sales", "transactions"],
                "validation_rules": {
                    "period": {"type": str, "min_length": 3},
                    "total_sales": {"type": (int, float), "min_value": 0},
                    "transactions": {"type": list, "min_length": 1}
                }
            },
            BusinessDataType.FINANCIAL_SUMMARY: {
                "required_fields": ["period", "revenue", "expenses", "profit"],
                "validation_rules": {
                    "period": {"type": str, "min_length": 3},
                    "revenue": {"type": (int, float), "min_value": 0},
                    "expenses": {"type": (int, float), "min_value": 0},
                    "profit": {"type": (int, float)}
                }
            },
            BusinessDataType.CUSTOMER_FEEDBACK: {
                "required_fields": ["customer_id", "rating", "feedback_text"],
                "validation_rules": {
                    "customer_id": {"type": str, "min_length": 3},
                    "rating": {"type": (int, float), "min_value": 1, "max_value": 5},
                    "feedback_text": {"type": str, "min_length": 10}
                }
            }
        }
    
    def validate_data(self, data: Dict[str, Any], data_type: BusinessDataType) -> Dict[str, Any]:
        """Validate data according to business rules"""
        if data_type not in self.validation_rules:
            raise ValueError(f"Unsupported data type: {data_type}")
        
        rules = self.validation_rules[data_type]
        errors = []
        
        # Check required fields
        for field in rules["required_fields"]:
            if field not in data:
                errors.append(f"Missing required field: {field}")
        
        # Validate field types and constraints
        for field, constraints in rules["validation_rules"].items():
            if field in data:
                value = data[field]
                
                # Type validation
                if "type" in constraints:
                    expected_type = constraints["type"]
                    if not isinstance(value, expected_type):
                        errors.append(f"Field {field} must be of type {expected_type}")
                
                # String length validation
                if "min_length" in constraints and isinstance(value, str):
                    if len(value) < constraints["min_length"]:
                        errors.append(f"Field {field} must be at least {constraints['min_length']} characters")
                
                # Numeric validation
                if "min_value" in constraints and isinstance(value, (int, float)):
                    if value < constraints["min_value"]:
                        errors.append(f"Field {field} must be at least {constraints['min_value']}")
                
                # Numeric validation with max value
                if "max_value" in constraints and isinstance(value, (int, float)):
                    if value > constraints["max_value"]:
                        errors.append(f"Field {field} must be at most {constraints['max_value']}")
                
                # List length validation
                if "min_length" in constraints and isinstance(value, list):
                    if len(value) < constraints["min_length"]:
                        errors.append(f"Field {field} must have at least {constraints['min_length']} items")
        
        if errors:
            raise ValueError(f"Validation errors: {'; '.join(errors)}")
        
        return {"status": "valid", "errors": []}
    
    def normalize_data(self, data: Dict[str, Any], data_type: BusinessDataType) -> Dict[str, Any]:
        """Normalize data to standard format"""
        normalized = data.copy()
        
        if data_type == BusinessDataType.SALES_SUMMARY:
            # Normalize sales data
            if "total_sales" in normalized:
                normalized["total_sales"] = round(float(normalized["total_sales"]), 2)
            if "period" in normalized:
                normalized["period"] = normalized["period"].strip().upper()
        
        elif data_type == BusinessDataType.FINANCIAL_SUMMARY:
            # Normalize financial data
            for field in ["revenue", "expenses", "profit"]:
                if field in normalized:
                    normalized[field] = round(float(normalized[field]), 2)
            if "period" in normalized:
                normalized["period"] = normalized["period"].strip().upper()
        
        elif data_type == BusinessDataType.CUSTOMER_FEEDBACK:
            # Normalize feedback data
            if "rating" in normalized:
                normalized["rating"] = round(float(normalized["rating"]), 1)
            if "feedback_text" in normalized:
                normalized["feedback_text"] = normalized["feedback_text"].strip()
        
        # Add processing metadata
        normalized["_processed_at"] = datetime.now().isoformat()
        normalized["_data_type"] = data_type.value
        
        return normalized
    
    async def process_data(self, request: ProcessDataRequest) -> ProcessDataResponse:
        """Process data through validation and normalization pipeline"""
        request_id = request.request_id
        
        try:
            logger.info(f"Processing data request: {request_id}")
            
            # Store processing start
            self.processing_history[request_id] = {
                "start_time": datetime.now(),
                "data_type": request.metadata.data_type,
                "status": ProcessingStatus.PROCESSING
            }
            
            # Validate data
            validation_result = self.validate_data(request.content, request.metadata.data_type)
            
            # Normalize data
            normalized_data = self.normalize_data(request.content, request.metadata.data_type)
            
            # Update processing history
            processing_time = (datetime.now() - self.processing_history[request_id]["start_time"]).total_seconds()
            self.processing_history[request_id].update({
                "end_time": datetime.now(),
                "status": ProcessingStatus.COMPLETED,
                "validation_result": validation_result,
                "output_size": len(str(normalized_data))
            })
            
            logger.info(f"Successfully processed data request: {request_id}")
            
            return ProcessDataResponse(
                request_id=request_id,
                status=ProcessingStatus.COMPLETED,
                processed_data=normalized_data,
                validation_errors=None,
                enrichment_applied=["normalization", "metadata_injection"],
                data_quality_score=1.0,
                processing_time_ms=int(processing_time * 1000)
            )
            
        except Exception as e:
            error_msg = str(e)
            logger.error(f"Error processing data request {request_id}: {error_msg}")
            
            # Update processing history with error
            processing_time = (datetime.now() - self.processing_history[request_id]["start_time"]).total_seconds()
            self.processing_history[request_id].update({
                "end_time": datetime.now(),
                "status": ProcessingStatus.FAILED,
                "error": error_msg
            })
            
            return ProcessDataResponse(
                request_id=request_id,
                status=ProcessingStatus.FAILED,
                message=error_msg,
                processed_data=None,
                validation_errors=[error_msg],
                processing_time_ms=int(processing_time * 1000)
            )

# Global processor instance
processor = DataProcessor()
settings = DataProcessorSettings()

# Service registration with Service Registry
async def register_with_service_registry():
    """Register this service with the Service Registry"""
    registration = ServiceRegistration(
        service_id=f"data-processor-{settings.service_port}",
        service_type=ServiceType.DATA_PROCESSING,
        host=settings.service_host,
        port=settings.service_port,
        endpoints={
            "process": f"http://{settings.service_host}:{settings.service_port}/process",
            "health": f"http://{settings.service_host}:{settings.service_port}/health",
            "status": f"http://{settings.service_host}:{settings.service_port}/status"
        },
        metadata={
            "version": "1.0.0",
            "supported_data_types": [dt.value for dt in BusinessDataType],
            "max_data_size": 10000000  # 10MB
        }
    )
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"http://{settings.registry_host}:{settings.registry_port}/register",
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
                    f"http://{settings.registry_host}:{settings.registry_port}/heartbeat",
                    json={"service_id": f"data-processor-{settings.service_port}"},
                    timeout=10.0
                )
        except Exception as e:
            logger.warning(f"Heartbeat failed: {e}")
        
        await asyncio.sleep(30)  # Send heartbeat every 30 seconds

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan management"""
    # Startup
    logger.info("Starting Data Processor Service...")
    await register_with_service_registry()
    
    # Start heartbeat task
    heartbeat_task = asyncio.create_task(send_heartbeat())
    
    yield
    
    # Shutdown
    logger.info("Shutting down Data Processor Service...")
    heartbeat_task.cancel()
    try:
        await heartbeat_task
    except asyncio.CancelledError:
        pass

# FastAPI application
app = FastAPI(
    title="Data Processor Service",
    description="MCP Data Processor for validation and normalization",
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

@app.post("/process", response_model=ProcessDataResponse)
async def process_data_endpoint(request: ProcessDataRequest):
    """Process data through validation and normalization pipeline"""
    return await processor.process_data(request)

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "data-processor",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0"
    }

@app.get("/status")
async def get_status():
    """Get service status and statistics"""
    total_requests = len(processor.processing_history)
    completed = sum(1 for h in processor.processing_history.values() 
                   if h.get("status") == ProcessingStatus.COMPLETED)
    failed = sum(1 for h in processor.processing_history.values() 
                if h.get("status") == ProcessingStatus.FAILED)
    
    return {
        "service": "data-processor",
        "status": ServiceStatus.HEALTHY,
        "statistics": {
            "total_requests": total_requests,
            "completed_requests": completed,
            "failed_requests": failed,
            "success_rate": completed / total_requests if total_requests > 0 else 0
        },
        "supported_data_types": [dt.value for dt in BusinessDataType],
        "uptime": datetime.now().isoformat(),
        "memory_usage": len(str(processor.processing_history))
    }

@app.get("/history/{request_id}")
async def get_processing_history(request_id: str):
    """Get processing history for a specific request"""
    if request_id not in processor.processing_history:
        raise HTTPException(status_code=404, detail="Request ID not found")
    
    return processor.processing_history[request_id]

@app.get("/history")
async def get_all_processing_history():
    """Get all processing history"""
    return {
        "total_requests": len(processor.processing_history),
        "history": processor.processing_history
    }

if __name__ == "__main__":
    import uvicorn
    
    logger.info(f"Starting Data Processor Service on {settings.service_host}:{settings.service_port}")
    uvicorn.run(
        app,
        host=settings.service_host,
        port=settings.service_port,
        log_level="info"
    )
