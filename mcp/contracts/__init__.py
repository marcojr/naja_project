"""
MCP Contracts Module
===================

This module provides all the contracts and interfaces for MCP services.
It includes data types, service interfaces, and configuration settings.

Usage:
    from mcp.contracts import BusinessDataType, ProcessDataRequest
    from mcp.contracts import get_service_config
    from mcp.contracts.settings import DataProcessorSettings
"""

# Data types and business models
from .data_types import (
    BusinessDataType,
    DataMetadata,
    SalesSummaryData,
    FinancialSummaryData,
)

# Service interfaces and communication contracts
from .service_interfaces import (
    # Base patterns
    BaseRequest,
    BaseResponse,
    ServiceStatus,
    ProcessingStatus,
    
    # Data Processor interfaces
    ProcessDataRequest,
    ProcessDataResponse,
    
    # RAG Context interfaces
    IndexDataRequest,
    IndexDataResponse,
    SearchDataRequest,
    SearchDataResponse,
    SearchResult,
    
    # LLM Summarizer interfaces
    SummarizeDataRequest,
    SummarizeDataResponse,
    
    # Quality Evaluator interfaces
    EvaluateQualityRequest,
    EvaluateQualityResponse,
    QualityMetric,
    
    # Service Registry interfaces
    RegisterServiceRequest,
    RegisterServiceResponse,
    DiscoverServicesRequest,
    DiscoverServicesResponse,
    ServiceInfo,
)

# Configuration settings
from .settings import (
    Environment,
    LogLevel,
    BaseServiceSettings,
    ServiceRegistrySettings,
    DataProcessorSettings,
    RAGContextSettings,
    LLMSummarizerSettings,
    QualityEvaluatorSettings,
    APIGatewaySettings,
    get_service_config,
    is_development,
    is_production,
    get_service_url,
)

# Version information
__version__ = "1.0.0"
__author__ = "MCP Development Team"

# Export lists for controlled imports
__all__ = [
    # Data types
    "BusinessDataType",
    "DataMetadata", 
    "SalesSummaryData",
    "FinancialSummaryData",
    
    # Base interfaces
    "BaseRequest",
    "BaseResponse",
    "ServiceStatus", 
    "ProcessingStatus",
    
    # Service interfaces
    "ProcessDataRequest",
    "ProcessDataResponse",
    "IndexDataRequest",
    "IndexDataResponse", 
    "SearchDataRequest",
    "SearchDataResponse",
    "SearchResult",
    "SummarizeDataRequest",
    "SummarizeDataResponse",
    "EvaluateQualityRequest",
    "EvaluateQualityResponse",
    "QualityMetric",
    "RegisterServiceRequest",
    "RegisterServiceResponse",
    "DiscoverServicesRequest", 
    "DiscoverServicesResponse",
    "ServiceInfo",
    
    # Configuration
    "Environment",
    "LogLevel",
    "BaseServiceSettings",
    "ServiceRegistrySettings",
    "DataProcessorSettings", 
    "RAGContextSettings",
    "LLMSummarizerSettings",
    "QualityEvaluatorSettings",
    "APIGatewaySettings",
    "get_service_config",
    "is_development",
    "is_production", 
    "get_service_url",
]
