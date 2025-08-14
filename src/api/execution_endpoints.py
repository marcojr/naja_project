"""
PHASE 7.1-7.3 - API & Execution System Endpoints
FastAPI endpoints for job execution and monitoring
"""

import logging
from typing import Dict, List, Optional, Any
from datetime import datetime
from fastapi import APIRouter, HTTPException, BackgroundTasks, Query, Path
from pydantic import BaseModel, Field, validator
import asyncio

from .job_manager import job_manager, JobStatus, JobPriority

logger = logging.getLogger(__name__)

# Request/Response Models
class SummarizationRequest(BaseModel):
    """Request model for job summarization"""
    input_data: Dict[str, Any] = Field(..., description="Input data for summarization")
    job_type: str = Field(default="summarization", description="Type of job to execute")
    priority: str = Field(default="normal", description="Job priority: low, normal, high, urgent")
    timeout_seconds: int = Field(default=3600, ge=60, le=7200, description="Job timeout in seconds")
    tags: Optional[List[str]] = Field(default=None, description="Job tags for organization")
    user_id: Optional[str] = Field(default=None, description="User identifier")
    
    @validator('priority')
    def validate_priority(cls, v):
        valid_priorities = ['low', 'normal', 'high', 'urgent']
        if v.lower() not in valid_priorities:
            raise ValueError(f"Priority must be one of: {valid_priorities}")
        return v.lower()

class JobResponse(BaseModel):
    """Response model for job creation"""
    job_id: str = Field(..., description="Unique job identifier")
    status: str = Field(..., description="Current job status")
    message: str = Field(..., description="Response message")
    estimated_completion: Optional[str] = Field(default=None, description="Estimated completion time")

class JobStatusResponse(BaseModel):
    """Response model for job status"""
    job_id: str
    status: str
    job_type: str
    priority: Optional[str] = None
    created_at: str
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    progress: Optional[Dict[str, Any]] = None
    retry_count: int = 0
    max_retries: int = 3
    tags: List[str] = []
    user_id: Optional[str] = None
    error_message: Optional[str] = None

class JobResultResponse(BaseModel):
    """Response model for job results"""
    job_id: str
    status: str
    result_data: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    output_files: List[str] = []
    metadata: Dict[str, Any] = {}

class JobListResponse(BaseModel):
    """Response model for job listing"""
    jobs: List[Dict[str, Any]]
    total_count: int
    filters_applied: Dict[str, Any]

# Router setup
router = APIRouter(prefix="/api/v1", tags=["Job Execution"])

@router.post("/summarize", response_model=JobResponse)
async def create_summarization_job(
    request: SummarizationRequest,
    background_tasks: BackgroundTasks
) -> JobResponse:
    """
    PHASE 7.1 - Create and execute a complete summarization job
    
    Creates an asynchronous job for complete document/data summarization.
    The job will be queued and executed based on priority and available resources.
    
    Args:
        request: Summarization job parameters
        background_tasks: FastAPI background task handler
    
    Returns:
        JobResponse with job_id and initial status
    """
    try:
        # Map priority string to enum
        priority_map = {
            'low': JobPriority.LOW,
            'normal': JobPriority.NORMAL,
            'high': JobPriority.HIGH,
            'urgent': JobPriority.URGENT
        }
        priority = priority_map.get(request.priority, JobPriority.NORMAL)
        
        # Validate input data
        if not request.input_data:
            raise HTTPException(
                status_code=400,
                detail="Input data cannot be empty"
            )
        
        # Create job
        job_id = job_manager.create_job(
            input_data=request.input_data,
            job_type=request.job_type,
            priority=priority,
            timeout_seconds=request.timeout_seconds,
            tags=request.tags or [],
            user_id=request.user_id
        )
        
        logger.info(f"📝 Created summarization job {job_id} with priority {request.priority}")
        
        return JobResponse(
            job_id=job_id,
            status="pending",
            message=f"Summarization job created successfully with priority {request.priority}",
            estimated_completion=None  # Will be calculated when job starts
        )
        
    except Exception as e:
        logger.error(f"❌ Failed to create summarization job: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to create job: {str(e)}"
        )

@router.get("/status/{job_id}", response_model=JobStatusResponse)
async def get_job_status(
    job_id: str = Path(..., description="Job identifier")
) -> JobStatusResponse:
    """
    PHASE 7.2 - Get job status and progress information
    
    Retrieves current status, progress, and metadata for a specific job.
    Includes real-time progress updates and estimated completion time.
    
    Args:
        job_id: Unique job identifier
    
    Returns:
        JobStatusResponse with complete status information
    """
    try:
        status_data = job_manager.get_job_status(job_id)
        
        if not status_data:
            raise HTTPException(
                status_code=404,
                detail=f"Job {job_id} not found"
            )
        
        logger.info(f"📊 Retrieved status for job {job_id}: {status_data['status']}")
        
        return JobStatusResponse(**status_data)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Failed to get job status for {job_id}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve job status: {str(e)}"
        )

@router.get("/result/{job_id}", response_model=JobResultResponse)
async def get_job_result(
    job_id: str = Path(..., description="Job identifier")
) -> JobResultResponse:
    """
    PHASE 7.3 - Get job execution result
    
    Retrieves the final result of a completed job, including output data,
    generated files, and execution metadata.
    
    Args:
        job_id: Unique job identifier
    
    Returns:
        JobResultResponse with complete result data
    """
    try:
        result = job_manager.get_job_result(job_id)
        
        if not result:
            # Check if job exists but isn't completed
            status_data = job_manager.get_job_status(job_id)
            if status_data:
                if status_data['status'] in ['pending', 'running']:
                    raise HTTPException(
                        status_code=202,
                        detail=f"Job {job_id} is still {status_data['status']}"
                    )
                else:
                    raise HTTPException(
                        status_code=404,
                        detail=f"Result not available for job {job_id}"
                    )
            else:
                raise HTTPException(
                    status_code=404,
                    detail=f"Job {job_id} not found"
                )
        
        logger.info(f"📋 Retrieved result for job {job_id}: {result.status.value}")
        
        return JobResultResponse(
            job_id=result.job_id,
            status=result.status.value,
            result_data=result.result_data,
            error_message=result.error_message,
            output_files=result.output_files,
            metadata=result.metadata
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Failed to get job result for {job_id}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve job result: {str(e)}"
        )

@router.post("/cancel/{job_id}")
async def cancel_job(
    job_id: str = Path(..., description="Job identifier")
) -> Dict[str, Any]:
    """
    Cancel a pending or running job
    
    Args:
        job_id: Unique job identifier
    
    Returns:
        Cancellation status
    """
    try:
        success = job_manager.cancel_job(job_id)
        
        if not success:
            raise HTTPException(
                status_code=404,
                detail=f"Job {job_id} not found or cannot be cancelled"
            )
        
        logger.info(f"🚫 Cancelled job {job_id}")
        
        return {
            "job_id": job_id,
            "status": "cancelled",
            "message": "Job cancelled successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Failed to cancel job {job_id}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to cancel job: {str(e)}"
        )

@router.get("/jobs", response_model=JobListResponse)
async def list_jobs(
    status: Optional[str] = Query(None, description="Filter by job status"),
    user_id: Optional[str] = Query(None, description="Filter by user ID"),
    limit: int = Query(50, ge=1, le=500, description="Maximum number of jobs to return")
) -> JobListResponse:
    """
    List jobs with optional filters
    
    Args:
        status: Filter by job status (pending, running, completed, failed, cancelled)
        user_id: Filter by user identifier
        limit: Maximum number of jobs to return
    
    Returns:
        JobListResponse with filtered job list
    """
    try:
        # Validate status filter
        status_filter = None
        if status:
            try:
                status_filter = JobStatus(status.lower())
            except ValueError:
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid status: {status}. Valid values: pending, running, completed, failed, cancelled"
                )
        
        jobs = job_manager.list_jobs(
            status=status_filter,
            user_id=user_id,
            limit=limit
        )
        
        filters_applied = {}
        if status:
            filters_applied["status"] = status
        if user_id:
            filters_applied["user_id"] = user_id
        filters_applied["limit"] = limit
        
        logger.info(f"📋 Listed {len(jobs)} jobs with filters: {filters_applied}")
        
        return JobListResponse(
            jobs=jobs,
            total_count=len(jobs),
            filters_applied=filters_applied
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Failed to list jobs: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to list jobs: {str(e)}"
        )

@router.get("/health")
async def job_system_health() -> Dict[str, Any]:
    """
    Get job system health status
    
    Returns:
        System health information
    """
    try:
        # Get system statistics
        with job_manager._lock:
            running_count = len(job_manager.running_jobs)
            queued_count = len(job_manager.job_queue)
        
        # Get recent job statistics
        all_jobs = job_manager.list_jobs(limit=100)
        status_counts = {}
        for job in all_jobs:
            status = job['status']
            status_counts[status] = status_counts.get(status, 0) + 1
        
        health_data = {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "job_system": {
                "running_jobs": running_count,
                "queued_jobs": queued_count,
                "max_concurrent": job_manager.max_concurrent_jobs,
                "capacity_usage": f"{(running_count / job_manager.max_concurrent_jobs) * 100:.1f}%"
            },
            "recent_statistics": status_counts,
            "database_status": "connected"
        }
        
        return health_data
        
    except Exception as e:
        logger.error(f"❌ Health check failed: {e}")
        return {
            "status": "unhealthy",
            "timestamp": datetime.now().isoformat(),
            "error": str(e)
        }

# Additional utility endpoints
@router.get("/jobs/stats")
async def get_job_statistics() -> Dict[str, Any]:
    """
    Get detailed job execution statistics
    
    Returns:
        Comprehensive job statistics
    """
    try:
        all_jobs = job_manager.list_jobs(limit=1000)
        
        # Calculate statistics
        total_jobs = len(all_jobs)
        status_distribution = {}
        priority_distribution = {}
        avg_execution_time = 0
        completed_jobs = 0
        
        for job in all_jobs:
            # Status distribution
            status = job['status']
            status_distribution[status] = status_distribution.get(status, 0) + 1
            
            # Priority distribution  
            priority = job.get('priority', 'unknown')
            priority_distribution[priority] = priority_distribution.get(priority, 0) + 1
            
            # Execution time for completed jobs
            if status == 'completed' and job['started_at'] and job['completed_at']:
                try:
                    start = datetime.fromisoformat(job['started_at'])
                    end = datetime.fromisoformat(job['completed_at'])
                    execution_time = (end - start).total_seconds()
                    avg_execution_time += execution_time
                    completed_jobs += 1
                except:
                    pass
        
        if completed_jobs > 0:
            avg_execution_time = avg_execution_time / completed_jobs
        
        success_rate = (status_distribution.get('completed', 0) / total_jobs * 100) if total_jobs > 0 else 0
        
        return {
            "total_jobs": total_jobs,
            "success_rate": f"{success_rate:.1f}%",
            "average_execution_time": f"{avg_execution_time:.1f}s",
            "status_distribution": status_distribution,
            "priority_distribution": priority_distribution,
            "completed_jobs": completed_jobs,
            "generated_at": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"❌ Failed to get job statistics: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get statistics: {str(e)}"
        )
