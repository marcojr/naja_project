"""
Data Input API Module

This module provides comprehensive file upload and data ingestion capabilities
for the NAJA project's Phase 3 implementation.

Key Features:
- File upload with validation
- Rate limiting and security
- MCP service integration
- Background processing
- Real-time status tracking
- Bulk upload support

Usage:
    from app.api.data_input import router
    app.include_router(router)
"""

from .endpoints import router
from .models import (
    BusinessDataType,
    SupportedFileType,
    UploadStatus,
    UploadResponse,
    UploadRequest,
    ValidationResult,
    FileMetadata
)

__all__ = [
    "router",
    "BusinessDataType", 
    "SupportedFileType",
    "UploadStatus",
    "UploadResponse",
    "UploadRequest",
    "ValidationResult",
    "FileMetadata"
]

__version__ = "1.0.0"
