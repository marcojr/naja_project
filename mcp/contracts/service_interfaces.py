"""
MCP Service Interfaces - Request/Response Contracts
==================================================

This file defines the communication contracts between MCP services.
Each service has specific request/response patterns that ensure:

1. Type safety between service calls
2. Consistent error handling
3. Standardized response formats
4. Clear API contracts

Services in our MCP architecture:
- Data Processor: Validates and enriches incoming business data
- RAG Context: Indexes data for retrieval and search
- LLM Summarizer: Generates summaries using AI
- Quality Evaluator: Scores and validates data quality
- API Gateway: Routes requests and aggregates responses
- Service Registry: Manages service discovery
"""

from typing import List, Optional, Dict, Any, Union
from pydantic import BaseModel, Field
from datetime import datetime
from enum import Enum

from .data_types import BusinessDataType, DataMetadata


class ServiceStatus(str, Enum):
    """Service health status indicators"""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    UNKNOWN = "unknown"


class ProcessingStatus(str, Enum):
    """Data processing status indicators"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


# ============================================================================
# BASE REQUEST/RESPONSE PATTERNS
# ============================================================================

class BaseRequest(BaseModel):
    """Base class for all service requests"""
    request_id: str = Field(..., description="Unique request identifier")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Request timestamp")
    source_service: Optional[str] = Field(default=None, description="Originating service name")


class BaseResponse(BaseModel):
    """Base class for all service responses"""
    request_id: str = Field(..., description="Original request identifier")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Response timestamp")
    status: ProcessingStatus = Field(..., description="Processing status")
    message: Optional[str] = Field(default=None, description="Status message or error details")
    processing_time_ms: Optional[int] = Field(default=None, description="Processing time in milliseconds")


# ============================================================================
# DATA PROCESSOR SERVICE INTERFACES
# ============================================================================

class ProcessDataRequest(BaseRequest):
    """Request to process business data"""
    metadata: DataMetadata = Field(..., description="Data metadata")
    content: Dict[str, Any] = Field(..., description="Raw business data content")
    validation_rules: Optional[Dict[str, Any]] = Field(default=None, description="Custom validation rules")
    enrichment_options: Optional[List[str]] = Field(default=None, description="Data enrichment options")


class ProcessDataResponse(BaseResponse):
    """Response from data processing"""
    processed_data: Optional[Dict[str, Any]] = Field(default=None, description="Processed and validated data")
    validation_errors: Optional[List[str]] = Field(default=None, description="Validation error messages")
    enrichment_applied: Optional[List[str]] = Field(default=None, description="Applied enrichment operations")
    data_quality_score: Optional[float] = Field(default=None, description="Quality score (0.0-1.0)")


# ============================================================================
# RAG CONTEXT SERVICE INTERFACES
# ============================================================================

class IndexDataRequest(BaseRequest):
    """Request to index data for RAG retrieval"""
    metadata: DataMetadata = Field(..., description="Data metadata")
    content: Dict[str, Any] = Field(..., description="Data to be indexed")
    index_options: Optional[Dict[str, Any]] = Field(default=None, description="Indexing configuration")
    vector_embeddings: Optional[List[float]] = Field(default=None, description="Pre-computed embeddings")


class IndexDataResponse(BaseResponse):
    """Response from data indexing"""
    document_id: Optional[str] = Field(default=None, description="Assigned document identifier")
    index_location: Optional[str] = Field(default=None, description="Storage location reference")
    embedding_dimensions: Optional[int] = Field(default=None, description="Vector embedding dimensions")


class SearchDataRequest(BaseRequest):
    """Request to search indexed data"""
    query: str = Field(..., description="Search query text")
    data_types: Optional[List[BusinessDataType]] = Field(default=None, description="Filter by data types")
    limit: Optional[int] = Field(default=10, description="Maximum results to return")
    similarity_threshold: Optional[float] = Field(default=0.7, description="Minimum similarity score")
    filters: Optional[Dict[str, Any]] = Field(default=None, description="Additional search filters")


class SearchResult(BaseModel):
    """Individual search result"""
    document_id: str = Field(..., description="Document identifier")
    metadata: DataMetadata = Field(..., description="Document metadata")
    content: Dict[str, Any] = Field(..., description="Document content")
    similarity_score: float = Field(..., description="Similarity score (0.0-1.0)")
    relevance_snippet: Optional[str] = Field(default=None, description="Relevant content excerpt")


class SearchDataResponse(BaseResponse):
    """Response from data search"""
    results: Optional[List[SearchResult]] = Field(default=None, description="Search results")
    total_matches: Optional[int] = Field(default=None, description="Total number of matches")
    query_embedding: Optional[List[float]] = Field(default=None, description="Query vector embedding")


# ============================================================================
# LLM SUMMARIZER SERVICE INTERFACES
# ============================================================================

class SummarizeDataRequest(BaseRequest):
    """Request to generate AI summary"""
    data_items: List[Dict[str, Any]] = Field(..., description="Data items to summarize")
    summary_type: str = Field(..., description="Type of summary (brief, detailed, executive)")
    context: Optional[str] = Field(default=None, description="Additional context for summary")
    target_length: Optional[int] = Field(default=None, description="Target summary length in words")
    include_metrics: Optional[bool] = Field(default=True, description="Include key metrics in summary")


class SummarizeDataResponse(BaseResponse):
    """Response from AI summarization"""
    summary: Optional[str] = Field(default=None, description="Generated summary text")
    key_insights: Optional[List[str]] = Field(default=None, description="Key insights extracted")
    confidence_score: Optional[float] = Field(default=None, description="Summary confidence (0.0-1.0)")
    token_usage: Optional[Dict[str, int]] = Field(default=None, description="LLM token usage stats")


# ============================================================================
# QUALITY EVALUATOR SERVICE INTERFACES
# ============================================================================

class EvaluateQualityRequest(BaseRequest):
    """Request to evaluate data quality"""
    data_item: Dict[str, Any] = Field(..., description="Data item to evaluate")
    metadata: DataMetadata = Field(..., description="Data metadata")
    quality_criteria: Optional[List[str]] = Field(default=None, description="Specific quality criteria")
    benchmark_data: Optional[Dict[str, Any]] = Field(default=None, description="Reference data for comparison")


class QualityMetric(BaseModel):
    """Individual quality metric result"""
    metric_name: str = Field(..., description="Quality metric name")
    score: float = Field(..., description="Quality score (0.0-1.0)")
    threshold: Optional[float] = Field(default=None, description="Acceptable threshold")
    passed: bool = Field(..., description="Whether metric passed threshold")
    details: Optional[str] = Field(default=None, description="Additional metric details")


class EvaluateQualityResponse(BaseResponse):
    """Response from quality evaluation"""
    overall_score: Optional[float] = Field(default=None, description="Overall quality score (0.0-1.0)")
    metrics: Optional[List[QualityMetric]] = Field(default=None, description="Individual quality metrics")
    recommendations: Optional[List[str]] = Field(default=None, description="Quality improvement suggestions")
    data_classification: Optional[str] = Field(default=None, description="Data quality classification")


# ============================================================================
# SERVICE REGISTRY INTERFACES
# ============================================================================

class RegisterServiceRequest(BaseRequest):
    """Request to register a service"""
    service_name: str = Field(..., description="Service name")
    service_url: str = Field(..., description="Service base URL")
    service_type: str = Field(..., description="Service type/category")
    health_check_url: Optional[str] = Field(default=None, description="Health check endpoint")
    metadata: Optional[Dict[str, Any]] = Field(default=None, description="Service metadata")


class RegisterServiceResponse(BaseResponse):
    """Response from service registration"""
    service_id: Optional[str] = Field(default=None, description="Assigned service identifier")
    registration_expiry: Optional[datetime] = Field(default=None, description="Registration expiration time")


class ServiceInfo(BaseModel):
    """Service information"""
    service_id: str = Field(..., description="Service identifier")
    service_name: str = Field(..., description="Service name")
    service_url: str = Field(..., description="Service base URL")
    service_type: str = Field(..., description="Service type")
    status: ServiceStatus = Field(..., description="Current service status")
    last_heartbeat: datetime = Field(..., description="Last heartbeat timestamp")
    metadata: Optional[Dict[str, Any]] = Field(default=None, description="Service metadata")


class DiscoverServicesRequest(BaseRequest):
    """Request to discover available services"""
    service_type: Optional[str] = Field(default=None, description="Filter by service type")
    status_filter: Optional[List[ServiceStatus]] = Field(default=None, description="Filter by service status")


class DiscoverServicesResponse(BaseResponse):
    """Response from service discovery"""
    services: Optional[List[ServiceInfo]] = Field(default=None, description="Available services")
    total_services: Optional[int] = Field(default=None, description="Total number of services")


# ============================================================================
# SERVICE TYPES AND REGISTRATION (Additional types for MCP services)
# ============================================================================

class ServiceType(str, Enum):
    """Types of services in the MCP system"""
    DATA_PROCESSING = "data_processing"
    RAG_CONTEXT = "rag_context"
    LLM_SUMMARIZATION = "llm_summarization"
    QUALITY_EVALUATION = "quality_evaluation"
    API_GATEWAY = "api_gateway"
    SERVICE_REGISTRY = "service_registry"


class ServiceRegistration(BaseModel):
    """Service registration information"""
    service_id: str = Field(..., description="Unique service identifier")
    service_type: ServiceType = Field(..., description="Type of service")
    host: str = Field(..., description="Service host address")
    port: int = Field(..., description="Service port number")
    endpoints: Dict[str, str] = Field(..., description="Available service endpoints")
    metadata: Optional[Dict[str, Any]] = Field(default=None, description="Additional service metadata")
