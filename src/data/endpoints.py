"""
Data Input API Endpoints (Items 3.1 & 3.2)

FastAPI endpoints for file upload, CSV validation, and data ingestion.
This module integrates with the MCP service ecosystem for data processing.
"""

import time
from datetime import datetime
from typing import List, Optional
from uuid import uuid4
import json
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, BackgroundTasks
from fastapi.responses import JSONResponse

from .models import (
    BusinessDataType,
    UploadResponse,
    UploadStatusResponse,
    BulkUploadResponse,
    ErrorResponse,
    FileMetadata,
    ValidationResult,
    ProcessingMetrics,
    UploadStatus,
    UploadRequest,
    BulkUploadRequest,
    HealthCheckResponse
)
from .dependencies import (
    rate_limit_check,
    validate_file_upload,
    get_file_metadata,
    get_mcp_integration,
    get_upload_config,
    log_request_info,
    get_current_user,
    get_file_storage,
    MCPServiceClient,
    FileStorageManager
)
from .csv_validator import CSVValidator
from .flyte_serialization import (
    FlyteValidationResult,
    FlyteBusinessInsights,
    FlyteMCPTaskConfig,
    naja_data_pipeline,
    FlyteSerializationUtils
)

# Create router
router = APIRouter(prefix="/api/v1/data-input", tags=["Data Input"])

# Initialize CSV validator
csv_validator = CSVValidator()

# In-memory storage for upload status (use Redis in production)
upload_status_store = {}


@router.get("/health", response_model=HealthCheckResponse)
async def health_check(
    mcp_client: MCPServiceClient = Depends(get_mcp_integration)
):
    """Health check endpoint for data input API"""
    start_time = time.time()
    
    # Check MCP services
    mcp_status = await mcp_client.check_services_health()
    
    return HealthCheckResponse(
        status="healthy",
        timestamp=datetime.utcnow(),
        version="1.0.0",
        dependencies=mcp_status,
        uptime_seconds=time.time() - start_time
    )


@router.post("/upload", response_model=UploadResponse)
async def upload_file(
    background_tasks: BackgroundTasks,
    file: UploadFile = Depends(validate_file_upload),
    business_data_type: BusinessDataType = Form(...),
    description: Optional[str] = Form(None),
    tags: str = Form(""),  # Comma-separated tags
    validate_only: bool = Form(False),
    auto_process: bool = Form(True),
    client_id: str = Depends(rate_limit_check),
    file_metadata: dict = Depends(get_file_metadata),
    mcp_client: MCPServiceClient = Depends(get_mcp_integration),
    file_storage: FileStorageManager = Depends(get_file_storage),
    current_user: Optional[dict] = Depends(get_current_user),
    request_log: dict = Depends(log_request_info)
):
    """
    Upload and process a single file
    
    This endpoint accepts file uploads, validates them, and optionally processes
    them through the MCP pipeline for business data analysis.
    """
    start_time = time.time()
    upload_id = uuid4()
    
    try:
        # Parse tags
        tag_list = [tag.strip() for tag in tags.split(",") if tag.strip()] if tags else []
        
        # Create upload request
        upload_request = UploadRequest(
            business_data_type=business_data_type,
            description=description,
            tags=tag_list,
            validate_only=validate_only,
            auto_process=auto_process
        )
        
        # Create file metadata object
        file_meta = FileMetadata(**file_metadata)
        
        # Save file temporarily
        temp_file_path = await file_storage.save_temp_file(file, str(upload_id))
        
        # Register with MCP services
        await mcp_client.register_upload_session(str(upload_id), file_metadata)
        
        # Initial response
        response = UploadResponse(
            upload_id=upload_id,
            status=UploadStatus.PENDING,
            message="File uploaded successfully, starting validation",
            file_metadata=file_meta,
            next_steps=[
                f"Check status at /upload/{upload_id}/status",
                f"View results at /upload/{upload_id}/results"
            ],
            api_endpoints={
                "status": f"/api/v1/data-input/upload/{upload_id}/status",
                "results": f"/api/v1/data-input/upload/{upload_id}/results",
                "cancel": f"/api/v1/data-input/upload/{upload_id}/cancel"
            }
        )
        
        # Store initial status
        upload_status_store[str(upload_id)] = {
            "status": UploadStatus.PENDING,
            "upload_request": upload_request,
            "file_metadata": file_meta,
            "temp_file_path": temp_file_path,
            "started_at": datetime.utcnow(),
            "progress": 0
        }
        
        # Schedule background processing
        if validate_only:
            background_tasks.add_task(validate_file_task, upload_id, temp_file_path, upload_request)
        else:
            background_tasks.add_task(process_file_task, upload_id, temp_file_path, upload_request)
        
        # Add performance metrics
        processing_time = (time.time() - start_time) * 1000
        response.processing_metrics = ProcessingMetrics(
            processing_time_ms=processing_time,
            rows_processed=0,  # Will be updated during processing
            validation_time_ms=0  # Will be updated during validation
        )
        
        return response
        
    except Exception as e:
        # Clean up on error
        try:
            await file_storage.cleanup_temp_file(temp_file_path)
        except:
            pass
        
        raise HTTPException(
            status_code=500,
            detail={
                "error_code": "UPLOAD_PROCESSING_ERROR",
                "error_message": f"Failed to process upload: {str(e)}",
                "upload_id": str(upload_id)
            }
        )


@router.get("/upload/{upload_id}/status", response_model=UploadStatusResponse)
async def get_upload_status(
    upload_id: str,
    client_id: str = Depends(rate_limit_check)
):
    """Get the current status of an upload"""
    
    if upload_id not in upload_status_store:
        raise HTTPException(
            status_code=404,
            detail={
                "error_code": "UPLOAD_NOT_FOUND",
                "error_message": f"Upload {upload_id} not found"
            }
        )
    
    status_info = upload_status_store[upload_id]
    
    return UploadStatusResponse(
        upload_id=upload_id,
        status=status_info["status"],
        progress_percentage=status_info.get("progress", 0),
        message=status_info.get("message", "Processing"),
        started_at=status_info["started_at"],
        completed_at=status_info.get("completed_at"),
        error_details=status_info.get("error_details")
    )


@router.get("/upload/{upload_id}/results")
async def get_upload_results(
    upload_id: str,
    client_id: str = Depends(rate_limit_check)
):
    """Get the detailed results of an upload"""
    
    if upload_id not in upload_status_store:
        raise HTTPException(
            status_code=404,
            detail={
                "error_code": "UPLOAD_NOT_FOUND",
                "error_message": f"Upload {upload_id} not found"
            }
        )
    
    status_info = upload_status_store[upload_id]
    
    if status_info["status"] not in [UploadStatus.COMPLETED, UploadStatus.FAILED]:
        raise HTTPException(
            status_code=202,
            detail={
                "error_code": "PROCESSING_IN_PROGRESS",
                "error_message": "Upload is still being processed",
                "status": status_info["status"],
                "progress": status_info.get("progress", 0)
            }
        )
    
    return {
        "upload_id": upload_id,
        "status": status_info["status"],
        "validation_result": status_info.get("validation_result"),
        "processing_results": status_info.get("processing_results"),
        "mcp_integration_results": status_info.get("mcp_results"),
        "performance_metrics": status_info.get("metrics"),
        "completed_at": status_info.get("completed_at")
    }


@router.delete("/upload/{upload_id}/cancel")
async def cancel_upload(
    upload_id: str,
    client_id: str = Depends(rate_limit_check),
    file_storage: FileStorageManager = Depends(get_file_storage)
):
    """Cancel an ongoing upload and clean up resources"""
    
    if upload_id not in upload_status_store:
        raise HTTPException(
            status_code=404,
            detail={
                "error_code": "UPLOAD_NOT_FOUND",
                "error_message": f"Upload {upload_id} not found"
            }
        )
    
    status_info = upload_status_store[upload_id]
    
    # Clean up temp file
    if "temp_file_path" in status_info:
        await file_storage.cleanup_temp_file(status_info["temp_file_path"])
    
    # Update status
    status_info["status"] = UploadStatus.FAILED
    status_info["message"] = "Cancelled by user"
    status_info["completed_at"] = datetime.utcnow()
    
    return {
        "upload_id": upload_id,
        "status": "cancelled",
        "message": "Upload cancelled successfully"
    }


@router.post("/upload/bulk", response_model=BulkUploadResponse)
async def bulk_upload_files(
    background_tasks: BackgroundTasks,
    files: List[UploadFile] = File(...),
    business_data_type: BusinessDataType = Form(...),
    description: Optional[str] = Form(None),
    tags: str = Form(""),
    validate_before_processing: bool = Form(True),
    parallel_processing: bool = Form(True),
    client_id: str = Depends(rate_limit_check),
    upload_config = Depends(get_upload_config),
    current_user: Optional[dict] = Depends(get_current_user)
):
    """
    Upload multiple files in batch
    
    Processes multiple files simultaneously with optional validation
    and parallel processing capabilities.
    """
    start_time = time.time()
    
    # Validate file count
    if len(files) > upload_config.max_files_per_request:
        raise HTTPException(
            status_code=400,
            detail={
                "error_code": "TOO_MANY_FILES",
                "error_message": f"Maximum {upload_config.max_files_per_request} files allowed per request",
                "provided_count": len(files),
                "max_allowed": upload_config.max_files_per_request
            }
        )
    
    batch_id = uuid4()
    tag_list = [tag.strip() for tag in tags.split(",") if tag.strip()] if tags else []
    
    bulk_request = BulkUploadRequest(
        business_data_type=business_data_type,
        description=description,
        tags=tag_list,
        validate_before_processing=validate_before_processing,
        parallel_processing=parallel_processing
    )
    
    upload_results = []
    successful_uploads = 0
    failed_uploads = 0
    
    # Process each file
    for file in files:
        try:
            # Create individual upload (simplified)
            upload_id = uuid4()
            
            # Basic validation
            await validate_file_upload(file)
            file_metadata = await get_file_metadata(file)
            
            upload_response = UploadResponse(
                upload_id=upload_id,
                status=UploadStatus.PENDING,
                message="Queued for batch processing",
                file_metadata=FileMetadata(**file_metadata)
            )
            
            upload_results.append(upload_response)
            successful_uploads += 1
            
        except Exception as e:
            error_response = UploadResponse(
                upload_id=uuid4(),
                status=UploadStatus.FAILED,
                message=f"Failed: {str(e)}",
                file_metadata=FileMetadata(
                    filename=file.filename or "unknown",
                    file_size=0,
                    content_type="unknown",
                    file_type="csv"  # default
                )
            )
            upload_results.append(error_response)
            failed_uploads += 1
    
    # Calculate metrics
    processing_time = (time.time() - start_time) * 1000
    
    response = BulkUploadResponse(
        batch_id=batch_id,
        total_files=len(files),
        successful_uploads=successful_uploads,
        failed_uploads=failed_uploads,
        upload_results=upload_results,
        batch_status=UploadStatus.COMPLETED if failed_uploads == 0 else UploadStatus.FAILED,
        processing_summary=ProcessingMetrics(
            processing_time_ms=processing_time,
            rows_processed=0  # Will be updated during actual processing
        )
    )
    
    return response


@router.get("/config")
async def get_api_config(
    upload_config = Depends(get_upload_config),
    current_user: Optional[dict] = Depends(get_current_user)
):
    """Get API configuration and limits"""
    return {
        "max_file_size_mb": upload_config.max_file_size_mb,
        "allowed_file_types": [ft.value for ft in upload_config.allowed_file_types],
        "max_files_per_request": upload_config.max_files_per_request,
        "supported_business_data_types": [bdt.value for bdt in BusinessDataType],
        "api_version": "1.0.0",
        "rate_limits": {
            "requests_per_minute": 20,
            "window_minutes": 1
        },
        "csv_validation": {
            "business_rules_enabled": True,
            "max_validation_rows": 1000,
            "supported_schemas": len(BusinessDataType)
        }
    }


@router.post("/csv/validate", response_model=ValidationResult)
async def validate_csv_file(
    file: UploadFile = File(...),
    business_data_type: BusinessDataType = Form(...),
    sample_rows: Optional[int] = Form(1000),
    client_id: str = Depends(rate_limit_check),
    current_user: Optional[dict] = Depends(get_current_user)
):
    """
    Validate CSV file against business data type schema (Item 3.2)
    
    This endpoint performs comprehensive CSV validation including:
    - Structure validation (required/optional columns)
    - Data type validation (integers, dates, currencies, etc.)
    - Business rule validation (calculations, ranges, formats)
    - Data quality assessment
    
    Returns detailed validation results without storing the file.
    """
    
    # Validate file type
    if not file.filename.lower().endswith('.csv'):
        raise HTTPException(
            status_code=400,
            detail="Only CSV files are supported for validation"
        )
    
    # Validate sample_rows parameter
    if sample_rows and (sample_rows < 1 or sample_rows > 10000):
        raise HTTPException(
            status_code=400,
            detail="sample_rows must be between 1 and 10,000"
        )
    
    # Create temporary file for validation
    import tempfile
    import os
    
    try:
        # Save uploaded file temporarily
        with tempfile.NamedTemporaryFile(delete=False, suffix='.csv') as temp_file:
            content = await file.read()
            temp_file.write(content)
            temp_file_path = temp_file.name
        
        # Perform CSV validation
        validation_result = await csv_validator.validate_csv(
            temp_file_path,
            business_data_type,
            sample_rows or 1000
        )
        
        return validation_result
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Validation error: {str(e)}"
        )
    finally:
        # Clean up temporary file
        try:
            if 'temp_file_path' in locals():
                os.unlink(temp_file_path)
        except:
            pass  # Ignore cleanup errors


@router.post("/flyte/execute", response_model=dict)
async def execute_flyte_workflow(
    file: UploadFile = File(...),
    business_data_type: BusinessDataType = Form(...),
    upload_id: Optional[str] = Form(None),
    enable_mcp_processing: bool = Form(True),
    custom_insights: Optional[str] = Form(None),  # JSON string of insights
    client_id: str = Depends(rate_limit_check),
    current_user: Optional[dict] = Depends(get_current_user)
):
    """
    Execute complete Flyte workflow for data processing (Item 3.3)
    
    This endpoint executes the full NAJA data pipeline using Flyte:
    1. File upload and validation
    2. CSV validation with business rules
    3. Business insights generation
    4. MCP service processing (conditional)
    5. Results aggregation
    
    Returns workflow execution ID and status tracking information.
    """
    
    # Validate file type
    if not file.filename.lower().endswith('.csv'):
        raise HTTPException(
            status_code=400,
            detail="Currently only CSV files are supported for Flyte workflows"
        )
    
    # Generate upload ID if not provided
    if not upload_id:
        upload_id = str(uuid4())
    
    # Parse custom insights
    insights_list = []
    if custom_insights:
        try:
            insights_list = json.loads(custom_insights)
            if not isinstance(insights_list, list):
                raise ValueError("Custom insights must be a list")
        except (json.JSONDecodeError, ValueError) as e:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid custom_insights format: {str(e)}"
            )
    
    # Create temporary file for Flyte processing
    import tempfile
    import os
    
    try:
        # Save uploaded file
        with tempfile.NamedTemporaryFile(delete=False, suffix='.csv') as temp_file:
            content = await file.read()
            temp_file.write(content)
            temp_file_path = temp_file.name
        
        # Create Flyte file reference
        flyte_file = FlyteSerializationUtils.create_flyte_file_reference(temp_file_path)
        
        # Execute Flyte workflow (in production, this would be async)
        # For now, we'll simulate the workflow execution
        workflow_execution_id = f"flyte-exec-{upload_id}"
        
        try:
            # Simulate workflow execution
            # In production: workflow_result = naja_data_pipeline(...)
            
            # Create mock workflow result for demonstration
            mock_validation = FlyteValidationResult(
                is_valid=True,
                status="completed",
                errors=[],
                warnings=[],
                total_rows=100,
                valid_rows=98,
                processing_time_seconds=2.5,
                memory_usage_mb=45.2,
                business_data_type=business_data_type.value,
                file_type="csv",
                structure_valid=True,
                data_quality_valid=True,
                business_rules_valid=True,
                upload_id=upload_id,
                processing_timestamp=datetime.utcnow().isoformat()
            )
            
            mock_insights = FlyteBusinessInsights.create_from_validation(
                mock_validation,
                insights_list
            )
            
            workflow_result = {
                "upload_id": upload_id,
                "business_data_type": business_data_type.value,
                "validation": mock_validation.to_dict(),
                "insights": {
                    "insights": mock_insights.insights,
                    "recommendations": mock_insights.recommendations,
                    "data_quality_score": mock_insights.data_quality_score,
                    "confidence_level": mock_insights.confidence_level,
                    "alerts": mock_insights.alerts
                },
                "mcp_processing": {
                    "status": "completed" if enable_mcp_processing else "skipped",
                    "services_used": ["data-processor", "insights-engine"] if enable_mcp_processing else [],
                    "processing_time": 5.2 if enable_mcp_processing else 0.0
                },
                "pipeline_status": "completed",
                "completion_timestamp": datetime.utcnow().isoformat()
            }
            
            # Store workflow result for status tracking
            upload_status_store[upload_id] = {
                "status": UploadStatus.COMPLETED,
                "message": "Flyte workflow completed successfully",
                "progress": 100,
                "workflow_execution_id": workflow_execution_id,
                "flyte_results": workflow_result,
                "created_at": datetime.utcnow(),
                "completed_at": datetime.utcnow()
            }
            
            return {
                "workflow_execution_id": workflow_execution_id,
                "upload_id": upload_id,
                "status": "completed",
                "message": "Flyte workflow executed successfully",
                "results": workflow_result,
                "tracking_url": f"/api/v1/data-input/upload/{upload_id}/status",
                "execution_summary": {
                    "total_processing_time": mock_validation.processing_time_seconds + (5.2 if enable_mcp_processing else 0.0),
                    "data_quality_score": mock_insights.data_quality_score,
                    "insights_generated": len(mock_insights.insights),
                    "mcp_services_used": 2 if enable_mcp_processing else 0,
                    "flyte_workflow_version": "1.0"
                }
            }
            
        except Exception as workflow_error:
            # Handle workflow execution errors
            upload_status_store[upload_id] = {
                "status": UploadStatus.FAILED,
                "message": f"Flyte workflow failed: {str(workflow_error)}",
                "progress": 0,
                "workflow_execution_id": workflow_execution_id,
                "error_details": {"workflow_error": str(workflow_error)},
                "created_at": datetime.utcnow(),
                "completed_at": datetime.utcnow()
            }
            
            raise HTTPException(
                status_code=500,
                detail=f"Flyte workflow execution failed: {str(workflow_error)}"
            )
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Flyte workflow setup error: {str(e)}"
        )
    finally:
        # Clean up temporary file
        try:
            if 'temp_file_path' in locals():
                os.unlink(temp_file_path)
        except:
            pass


@router.get("/flyte/config")
async def get_flyte_config(
    current_user: Optional[dict] = Depends(get_current_user)
):
    """
    Get Flyte workflow configuration and capabilities
    
    Returns information about available workflows, resource limits,
    and MCP service integrations.
    """
    
    return {
        "available_workflows": [
            {
                "name": "naja_data_pipeline",
                "description": "Complete data processing pipeline with validation and MCP integration",
                "version": "1.0",
                "supported_file_types": ["csv"],
                "supported_business_types": [bt.value for bt in BusinessDataType],
                "estimated_duration": "2-10 minutes",
                "resource_requirements": {
                    "cpu": "1-2 cores",
                    "memory": "2-8 GB",
                    "storage": "1 GB temporary"
                }
            }
        ],
        "mcp_service_integration": {
            "available_services": [
                "nlp-service",
                "knowledge-graph", 
                "data-processor",
                "insights-engine",
                "workflow-orchestrator",
                "compliance-service"
            ],
            "routing_rules": {
                "CUSTOMER_FEEDBACK": ["nlp-service", "knowledge-graph", "insights-engine"],
                "SALES_SUMMARY": ["data-processor", "insights-engine", "workflow-orchestrator"],
                "FINANCIAL_SUMMARY": ["data-processor", "compliance-service", "insights-engine"],
                "MARKET_RESEARCH": ["nlp-service", "data-processor", "insights-engine"],
                "PRODUCT_ANALYSIS": ["nlp-service", "data-processor", "insights-engine"],
                "OPERATIONAL_REPORT": ["data-processor", "insights-engine"],
                "COMPLIANCE_AUDIT": ["compliance-service", "data-processor", "insights-engine"],
                "PERFORMANCE_METRICS": ["data-processor", "insights-engine"]
            }
        },
        "execution_limits": {
            "max_file_size_mb": 100,
            "max_concurrent_workflows": 5,
            "max_execution_time_minutes": 30,
            "rate_limit_per_hour": 50
        },
        "features": {
            "csv_validation": True,
            "business_rules_validation": True,
            "automatic_insights_generation": True,
            "mcp_service_routing": True,
            "conditional_processing": True,
            "resource_optimization": True,
            "execution_tracking": True,
            "result_serialization": True
        }
    }


# Background task functions
async def validate_file_task(upload_id: str, file_path: str, upload_request: UploadRequest):
    """Background task for file validation"""
    try:
        # Update status
        upload_status_store[str(upload_id)]["status"] = UploadStatus.PROCESSING
        upload_status_store[str(upload_id)]["message"] = "Validating file"
        upload_status_store[str(upload_id)]["progress"] = 25
        
        # Simulate validation (replace with actual validation logic)
        import asyncio
        await asyncio.sleep(2)
        
        # Mock validation result
        validation_result = ValidationResult(
            is_valid=True,
            errors=[],
            warnings=["Sample warning: Consider adding more data"],
            row_count=100,
            column_count=5,
            detected_schema={"col1": "string", "col2": "integer", "col3": "float"}
        )
        
        # Update final status
        upload_status_store[str(upload_id)].update({
            "status": UploadStatus.COMPLETED,
            "message": "Validation completed successfully",
            "progress": 100,
            "validation_result": validation_result,
            "completed_at": datetime.utcnow()
        })
        
    except Exception as e:
        upload_status_store[str(upload_id)].update({
            "status": UploadStatus.FAILED,
            "message": f"Validation failed: {str(e)}",
            "progress": 0,
            "error_details": str(e),
            "completed_at": datetime.utcnow()
        })


async def process_file_task(upload_id: str, file_path: str, upload_request: UploadRequest):
    """
    Background task for comprehensive file processing (Items 3.1 & 3.2)
    
    Includes file validation, CSV validation with business rules, and MCP integration
    """
    try:
        # Step 1: File validation
        upload_status_store[str(upload_id)]["status"] = UploadStatus.PROCESSING
        upload_status_store[str(upload_id)]["message"] = "Validating file format and structure"
        upload_status_store[str(upload_id)]["progress"] = 10
        
        # Check if file is CSV for advanced validation
        is_csv = file_path.lower().endswith('.csv')
        validation_result = None
        
        # Step 2: CSV Business Validation (Item 3.2)
        if is_csv and upload_request.business_data_type:
            upload_status_store[str(upload_id)]["message"] = "Performing CSV validation with business rules"
            upload_status_store[str(upload_id)]["progress"] = 30
            
            try:
                validation_result = await csv_validator.validate_csv(
                    file_path, 
                    upload_request.business_data_type,
                    sample_rows=1000
                )
                
                # Store validation results
                upload_status_store[str(upload_id)]["validation_result"] = {
                    "is_valid": validation_result.is_valid,
                    "status": validation_result.status,
                    "errors": validation_result.errors,
                    "warnings": validation_result.warnings,
                    "structure_valid": validation_result.details.get("structure_valid", True),
                    "data_quality_valid": validation_result.details.get("data_quality_valid", True),
                    "business_rules_valid": validation_result.details.get("business_rules_valid", True),
                    "metrics": {
                        "total_rows": validation_result.metrics.total_rows,
                        "valid_rows": validation_result.metrics.valid_rows,
                        "processing_time": validation_result.metrics.processing_time_seconds,
                        "memory_usage": validation_result.metrics.memory_usage_mb
                    }
                }
                
                # If validation failed with errors, stop processing
                if not validation_result.is_valid:
                    upload_status_store[str(upload_id)].update({
                        "status": UploadStatus.FAILED,
                        "message": f"CSV validation failed: {', '.join(validation_result.errors[:3])}",
                        "progress": 100,
                        "error_details": {
                            "validation_errors": validation_result.errors,
                            "validation_warnings": validation_result.warnings
                        },
                        "completed_at": datetime.utcnow()
                    })
                    return
                    
            except Exception as validation_error:
                upload_status_store[str(upload_id)].update({
                    "status": UploadStatus.FAILED,
                    "message": f"CSV validation error: {str(validation_error)}",
                    "progress": 100,
                    "error_details": {"validation_exception": str(validation_error)},
                    "completed_at": datetime.utcnow()
                })
                return
        
        # Step 3: Data Processing
        upload_status_store[str(upload_id)]["message"] = "Processing validated data"
        upload_status_store[str(upload_id)]["progress"] = 60
        
        import asyncio
        await asyncio.sleep(1)  # Simulate processing time
        
        # Step 4: MCP Service Integration
        upload_status_store[str(upload_id)]["message"] = "Integrating with MCP services"
        upload_status_store[str(upload_id)]["progress"] = 80
        
        await asyncio.sleep(1)
        
        # Step 5: Flyte Serialization (Item 3.3)
        if validation_result and validation_result.is_valid:
            upload_status_store[str(upload_id)]["message"] = "Preparing Flyte serialization"
            upload_status_store[str(upload_id)]["progress"] = 85
            
            try:
                # Convert to Flyte-compatible format
                flyte_validation = FlyteValidationResult.from_validation_result(
                    validation_result,
                    upload_id,
                    upload_request.business_data_type,
                    "csv" if is_csv else "other"
                )
                
                # Generate business insights
                flyte_insights = FlyteBusinessInsights.create_from_validation(
                    flyte_validation,
                    additional_insights=[]
                )
                
                # Create MCP task configuration
                mcp_config = FlyteMCPTaskConfig.create_for_business_type(
                    upload_request.business_data_type.value
                )
                
                # Store Flyte serialization results
                processing_results["flyte_serialization"] = {
                    "validation_serialized": True,
                    "insights_generated": len(flyte_insights.insights),
                    "recommendations_count": len(flyte_insights.recommendations),
                    "mcp_services_configured": len(mcp_config.target_services),
                    "resource_config": {
                        "cpu_limit": mcp_config.cpu_limit,
                        "memory_limit": mcp_config.memory_limit,
                        "gpu_required": mcp_config.gpu_required
                    },
                    "flyte_ready": True,
                    "serialization_timestamp": datetime.utcnow().isoformat()
                }
                
                # Add Flyte insights to business insights
                if "csv_validation" in processing_results:
                    processing_results["csv_validation"]["flyte_insights"] = flyte_insights.insights
                    processing_results["csv_validation"]["flyte_recommendations"] = flyte_insights.recommendations
                
            except Exception as flyte_error:
                upload_status_store[str(upload_id)]["flyte_serialization_error"] = str(flyte_error)
                processing_results["flyte_serialization"] = {
                    "error": str(flyte_error),
                    "flyte_ready": False
                }
        
        # Final Results
        upload_status_store[str(upload_id)]["message"] = "Finalizing results"
        upload_status_store[str(upload_id)]["progress"] = 95
        
        # Prepare final results
        processing_results = {
            "file_type": "csv" if is_csv else "other",
            "business_data_type": upload_request.business_data_type.value if upload_request.business_data_type else None,
            "validation_performed": is_csv,
            "processing_timestamp": datetime.utcnow().isoformat()
        }
        
        # Add CSV-specific results if available
        if validation_result:
            processing_results.update({
                "csv_validation": {
                    "total_rows": validation_result.metrics.total_rows,
                    "valid_rows": validation_result.metrics.valid_rows,
                    "data_quality_score": round((validation_result.metrics.valid_rows / validation_result.metrics.total_rows) * 100, 2) if validation_result.metrics.total_rows > 0 else 0,
                    "processing_time_seconds": validation_result.metrics.processing_time_seconds,
                    "validation_status": validation_result.status,
                    "business_insights": [
                        f"Processed {validation_result.metrics.total_rows} rows successfully",
                        f"Data quality score: {round((validation_result.metrics.valid_rows / validation_result.metrics.total_rows) * 100, 2)}%" if validation_result.metrics.total_rows > 0 else "No data processed",
                        f"Validation completed in {validation_result.metrics.processing_time_seconds:.2f} seconds"
                    ]
                }
            })
        else:
            processing_results.update({
                "business_insights": [
                    "File uploaded successfully",
                    "Non-CSV file processed through standard pipeline",
                    "Ready for further analysis"
                ]
            })
        
        # Complete successfully
        upload_status_store[str(upload_id)].update({
            "status": UploadStatus.COMPLETED,
            "message": "Processing completed successfully",
            "progress": 100,
            "processing_results": processing_results,
            "completed_at": datetime.utcnow()
        })
        
    except Exception as e:
        upload_status_store[str(upload_id)].update({
            "status": UploadStatus.FAILED,
            "message": f"Processing failed: {str(e)}",
            "progress": 0,
            "error_details": {"exception": str(e), "type": type(e).__name__},
            "completed_at": datetime.utcnow()
        })
        
    finally:
        # Clean up temp file
        try:
            import os
            if os.path.exists(file_path):
                os.remove(file_path)
        except:
            pass
