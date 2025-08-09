"""
FastAPI Dependencies for Data Input API

This module provides dependency injection for the data input API,
including file validation, rate limiting, and MCP service integration.
"""

import hashlib
import time
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from fastapi import Depends, HTTPException, Request, UploadFile
from fastapi.security import HTTPBearer
from collections import defaultdict
import aiofiles

from .models import SupportedFileType, UploadConfig


# Rate limiting storage (in production, use Redis)
rate_limit_storage: Dict[str, list] = defaultdict(list)

# Configuration instance
upload_config = UploadConfig()

# Security scheme (optional bearer token)
security = HTTPBearer(auto_error=False)


class RateLimiter:
    """Simple in-memory rate limiter"""
    
    def __init__(self, max_requests: int = 10, window_minutes: int = 1):
        self.max_requests = max_requests
        self.window_seconds = window_minutes * 60
    
    def is_allowed(self, client_id: str) -> bool:
        """Check if client is within rate limits"""
        now = time.time()
        # Clean old entries
        rate_limit_storage[client_id] = [
            timestamp for timestamp in rate_limit_storage[client_id]
            if now - timestamp < self.window_seconds
        ]
        
        # Check current count
        if len(rate_limit_storage[client_id]) >= self.max_requests:
            return False
        
        # Add current request
        rate_limit_storage[client_id].append(now)
        return True


# Rate limiter instance
rate_limiter = RateLimiter(max_requests=20, window_minutes=1)


async def get_client_id(request: Request) -> str:
    """Extract client identifier for rate limiting"""
    # Try to get from X-Forwarded-For header, fallback to remote address
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


async def rate_limit_check(
    request: Request,
    client_id: str = Depends(get_client_id)
) -> str:
    """Rate limiting dependency"""
    if not rate_limiter.is_allowed(client_id):
        raise HTTPException(
            status_code=429,
            detail={
                "error_code": "RATE_LIMIT_EXCEEDED",
                "error_message": "Too many requests. Please try again later.",
                "retry_after_seconds": 60
            }
        )
    return client_id


async def validate_file_upload(file: UploadFile) -> UploadFile:
    """Validate uploaded file against configuration rules"""
    
    # Check file size (read and reset)
    content = await file.read()
    await file.seek(0)  # Reset file pointer
    
    file_size_mb = len(content) / (1024 * 1024)
    if file_size_mb > upload_config.max_file_size_mb:
        raise HTTPException(
            status_code=413,
            detail={
                "error_code": "FILE_TOO_LARGE",
                "error_message": f"File size ({file_size_mb:.2f}MB) exceeds maximum allowed size ({upload_config.max_file_size_mb}MB)",
                "max_size_mb": upload_config.max_file_size_mb,
                "actual_size_mb": file_size_mb
            }
        )
    
    # Detect file type from filename
    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail={
                "error_code": "MISSING_FILENAME",
                "error_message": "File must have a filename"
            }
        )
    
    file_extension = file.filename.split('.')[-1].lower() if '.' in file.filename else ''
    
    try:
        detected_type = SupportedFileType(file_extension)
    except ValueError:
        raise HTTPException(
            status_code=415,
            detail={
                "error_code": "UNSUPPORTED_FILE_TYPE",
                "error_message": f"File type '{file_extension}' is not supported",
                "supported_types": [ft.value for ft in upload_config.allowed_file_types],
                "detected_type": file_extension
            }
        )
    
    if detected_type not in upload_config.allowed_file_types:
        raise HTTPException(
            status_code=415,
            detail={
                "error_code": "FILE_TYPE_NOT_ALLOWED",
                "error_message": f"File type '{detected_type.value}' is not allowed",
                "allowed_types": [ft.value for ft in upload_config.allowed_file_types]
            }
        )
    
    return file


async def calculate_file_checksum(file: UploadFile) -> str:
    """Calculate MD5 checksum of uploaded file"""
    content = await file.read()
    await file.seek(0)  # Reset file pointer
    
    checksum = hashlib.md5(content).hexdigest()
    return checksum


async def get_file_metadata(
    file: UploadFile,
    checksum: str = Depends(calculate_file_checksum)
) -> Dict[str, Any]:
    """Extract comprehensive file metadata"""
    
    # Get file size
    content = await file.read()
    await file.seek(0)  # Reset file pointer
    
    file_extension = file.filename.split('.')[-1].lower() if '.' in file.filename else ''
    detected_type = SupportedFileType(file_extension)
    
    metadata = {
        "filename": file.filename,
        "file_size": len(content),
        "content_type": file.content_type or "application/octet-stream",
        "file_type": detected_type,
        "checksum": checksum,
        "uploaded_at": datetime.utcnow()
    }
    
    return metadata


class MCPServiceClient:
    """Client for MCP service integration"""
    
    def __init__(self):
        self.service_registry_url = "http://localhost:8000"  # From MCP setup
        self.data_processor_url = "http://localhost:8001"
        self.api_gateway_url = "http://localhost:8005"
    
    async def check_services_health(self) -> Dict[str, str]:
        """Check health of MCP services"""
        # This will be implemented with actual HTTP calls to MCP services
        return {
            "service_registry": "healthy",
            "data_processor": "healthy", 
            "api_gateway": "healthy"
        }
    
    async def register_upload_session(self, upload_id: str, metadata: Dict[str, Any]) -> bool:
        """Register upload session with MCP services"""
        # Implementation will call MCP service registry
        return True


# MCP client instance
mcp_client = MCPServiceClient()


async def get_mcp_integration() -> MCPServiceClient:
    """Provide MCP service integration"""
    return mcp_client


async def get_upload_config() -> UploadConfig:
    """Provide upload configuration"""
    return upload_config


class RequestLogger:
    """Log request information for monitoring"""
    
    @staticmethod
    async def log_request(request: Request, client_id: str) -> Dict[str, Any]:
        """Log request details"""
        log_data = {
            "timestamp": datetime.utcnow(),
            "client_id": client_id,
            "method": request.method,
            "url": str(request.url),
            "headers": dict(request.headers),
            "user_agent": request.headers.get("user-agent", "unknown")
        }
        
        # In production, send to proper logging system
        print(f"[DATA_INPUT_API] {log_data}")
        return log_data


request_logger = RequestLogger()


async def log_request_info(
    request: Request,
    client_id: str = Depends(get_client_id)
) -> Dict[str, Any]:
    """Dependency for request logging"""
    return await request_logger.log_request(request, client_id)


# Authentication dependency (optional)
async def get_current_user(token = Depends(security)) -> Optional[Dict[str, Any]]:
    """Extract user information from JWT token (optional)"""
    if not token:
        return None
    
    # In production, validate JWT token here
    # For now, return a mock user
    return {
        "user_id": "anonymous",
        "permissions": ["upload", "read"],
        "authenticated": False
    }


class FileStorageManager:
    """Manage temporary file storage during processing"""
    
    def __init__(self, temp_dir: str = "/tmp/uploads"):
        self.temp_dir = temp_dir
    
    async def save_temp_file(self, file: UploadFile, upload_id: str) -> str:
        """Save uploaded file temporarily"""
        import os
        os.makedirs(self.temp_dir, exist_ok=True)
        
        file_path = f"{self.temp_dir}/{upload_id}_{file.filename}"
        
        async with aiofiles.open(file_path, 'wb') as f:
            content = await file.read()
            await f.write(content)
            await file.seek(0)  # Reset for further processing
        
        return file_path
    
    async def cleanup_temp_file(self, file_path: str) -> bool:
        """Clean up temporary file"""
        import os
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
            return True
        except Exception as e:
            print(f"Failed to cleanup temp file {file_path}: {e}")
            return False


# File storage manager instance
file_storage = FileStorageManager()


async def get_file_storage() -> FileStorageManager:
    """Provide file storage manager"""
    return file_storage
