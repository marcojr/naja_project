"""
MCP (Microservice Component Platform)
=====================================

A modular architecture for business data processing with AI capabilities.

This package provides:
- Service contracts and interfaces
- Common utilities and helpers
- Service implementations
- Configuration management

Architecture Overview:
- Service Registry: Service discovery and health monitoring
- Data Processor: Data validation and enrichment
- RAG Context: Vector indexing and semantic search
- LLM Summarizer: AI-powered content summarization
- Quality Evaluator: Data quality assessment
- API Gateway: Request routing and aggregation

Usage:
    from mcp.contracts import BusinessDataType, ProcessDataRequest
    from mcp.common import setup_logging, ServiceRegistryClient
"""

# Import main contracts for easy access
from .contracts import (
    BusinessDataType,
    DataMetadata,
    BaseRequest,
    BaseResponse,
    ProcessingStatus,
    get_service_config,
)

# Package metadata
__version__ = "1.0.0"
__title__ = "MCP - Microservice Component Platform"
__description__ = "Modular business data processing with AI capabilities"
__author__ = "MCP Development Team"
__license__ = "MIT"

# Main exports
__all__ = [
    "BusinessDataType",
    "DataMetadata", 
    "BaseRequest",
    "BaseResponse",
    "ProcessingStatus",
    "get_service_config",
]
