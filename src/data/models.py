"""
Data Input API Models

Pydantic models for request/response handling in the data input API.
These models define the structure for file upload responses, validation results,
and integration with the MCP service ecosystem.
"""

from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field
from uuid import UUID, uuid4


class SupportedFileType(str, Enum):
    """Supported file types for upload"""
    CSV = "csv"
    JSON = "json"
    TXT = "txt"
    XLSX = "xlsx"


class BusinessDataType(str, Enum):
    """Business data types supported by the MCP system"""
    SALES_SUMMARY = "sales_summary"
    FINANCIAL_SUMMARY = "financial_summary"
    CUSTOMER_FEEDBACK = "customer_feedback"
    OPERATIONAL_REPORT = "operational_report"
    PRODUCT_ANALYSIS = "product_analysis"
    MARKET_RESEARCH = "market_research"
    COMPLIANCE_AUDIT = "compliance_audit"
    PERFORMANCE_METRICS = "performance_metrics"


class UploadStatus(str, Enum):
    """Upload processing status"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    VALIDATION_ERROR = "validation_error"


class FileMetadata(BaseModel):
    """File metadata information"""
    filename: str = Field(..., description="Original filename")
    file_size: int = Field(..., description="File size in bytes")
    content_type: str = Field(..., description="MIME content type")
    file_type: SupportedFileType = Field(..., description="Detected file type")
    uploaded_at: datetime = Field(default_factory=datetime.utcnow, description="Upload timestamp")
    checksum: Optional[str] = Field(None, description="File checksum for integrity")


class ValidationResult(BaseModel):
    """Data validation result"""
    is_valid: bool = Field(..., description="Whether data is valid")
    errors: List[str] = Field(default_factory=list, description="Validation errors")
    warnings: List[str] = Field(default_factory=list, description="Validation warnings")
    row_count: Optional[int] = Field(None, description="Number of data rows")
    column_count: Optional[int] = Field(None, description="Number of columns")
    detected_schema: Optional[Dict[str, str]] = Field(None, description="Detected data schema")


class ProcessingMetrics(BaseModel):
    """Processing performance metrics"""
    processing_time_ms: float = Field(..., description="Processing time in milliseconds")
    memory_usage_mb: Optional[float] = Field(None, description="Peak memory usage in MB")
    rows_processed: Optional[int] = Field(None, description="Number of rows processed")
    validation_time_ms: Optional[float] = Field(None, description="Validation time in milliseconds")


class UploadRequest(BaseModel):
    """Upload request parameters"""
    business_data_type: BusinessDataType = Field(..., description="Type of business data")
    description: Optional[str] = Field(None, description="Optional description of the data")
    tags: List[str] = Field(default_factory=list, description="Tags for categorization")
    validate_only: bool = Field(False, description="Only validate, don't process")
    auto_process: bool = Field(True, description="Automatically process after validation")


class UploadResponse(BaseModel):
    """Upload response model"""
    upload_id: UUID = Field(default_factory=uuid4, description="Unique upload identifier")
    status: UploadStatus = Field(..., description="Current processing status")
    message: str = Field(..., description="Status message")
    file_metadata: FileMetadata = Field(..., description="File information")
    validation_result: Optional[ValidationResult] = Field(None, description="Validation results")
    processing_metrics: Optional[ProcessingMetrics] = Field(None, description="Performance metrics")
    mcp_integration: Optional[Dict[str, Any]] = Field(None, description="MCP service integration info")
    next_steps: List[str] = Field(default_factory=list, description="Suggested next actions")
    api_endpoints: Dict[str, str] = Field(default_factory=dict, description="Related API endpoints")


class UploadStatusResponse(BaseModel):
    """Upload status query response"""
    upload_id: UUID = Field(..., description="Upload identifier")
    status: UploadStatus = Field(..., description="Current status")
    progress_percentage: float = Field(..., description="Processing progress (0-100)")
    message: str = Field(..., description="Current status message")
    started_at: datetime = Field(..., description="Processing start time")
    completed_at: Optional[datetime] = Field(None, description="Processing completion time")
    error_details: Optional[str] = Field(None, description="Error details if failed")


class BulkUploadRequest(BaseModel):
    """Bulk upload request for multiple files"""
    business_data_type: BusinessDataType = Field(..., description="Type of business data")
    description: Optional[str] = Field(None, description="Batch description")
    tags: List[str] = Field(default_factory=list, description="Common tags for all files")
    validate_before_processing: bool = Field(True, description="Validate all files before processing")
    parallel_processing: bool = Field(True, description="Process files in parallel")


class BulkUploadResponse(BaseModel):
    """Bulk upload response"""
    batch_id: UUID = Field(default_factory=uuid4, description="Bulk upload batch identifier")
    total_files: int = Field(..., description="Total number of files")
    successful_uploads: int = Field(..., description="Number of successful uploads")
    failed_uploads: int = Field(..., description="Number of failed uploads")
    upload_results: List[UploadResponse] = Field(..., description="Individual upload results")
    batch_status: UploadStatus = Field(..., description="Overall batch status")
    processing_summary: ProcessingMetrics = Field(..., description="Batch processing metrics")


class ErrorResponse(BaseModel):
    """Standardized error response"""
    error_code: str = Field(..., description="Error code for programmatic handling")
    error_message: str = Field(..., description="Human-readable error message")
    details: Optional[Dict[str, Any]] = Field(None, description="Additional error details")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Error timestamp")
    request_id: Optional[str] = Field(None, description="Request identifier for tracking")


class HealthCheckResponse(BaseModel):
    """Health check response for data input API"""
    status: str = Field("healthy", description="Service health status")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Check timestamp")
    version: str = Field("1.0.0", description="API version")
    dependencies: Dict[str, str] = Field(default_factory=dict, description="Dependency status")
    uptime_seconds: float = Field(..., description="Service uptime in seconds")


# Configuration models
class UploadConfig(BaseModel):
    """Upload configuration settings"""
    max_file_size_mb: int = Field(10, description="Maximum file size in MB")
    allowed_file_types: List[SupportedFileType] = Field(
        default_factory=lambda: list(SupportedFileType),
        description="Allowed file types"
    )
    max_files_per_request: int = Field(5, description="Maximum files per bulk upload")
    validation_timeout_seconds: int = Field(30, description="Validation timeout")
    processing_timeout_seconds: int = Field(300, description="Processing timeout")
    enable_async_processing: bool = Field(True, description="Enable asynchronous processing")
