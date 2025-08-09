"""
Temporary Test Version of Settings
==================================

This is a simplified version for testing without pydantic-settings dependency.
"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from enum import Enum


class Environment(str, Enum):
    """Application environment types"""
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"
    TESTING = "testing"


class LogLevel(str, Enum):
    """Logging level options"""
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class BaseServiceSettings(BaseModel):
    """Base configuration shared by all MCP services"""
    
    # Application basics
    app_name: str = Field(default="MCP Service", description="Application name")
    app_version: str = Field(default="1.0.0", description="Application version")
    environment: Environment = Field(default=Environment.DEVELOPMENT, description="Runtime environment")
    debug: bool = Field(default=False, description="Debug mode flag")
    
    # Server configuration
    host: str = Field(default="0.0.0.0", description="Server bind address")
    port: int = Field(default=8000, description="Server port")
    workers: int = Field(default=1, description="Number of worker processes")
    
    # Logging
    log_level: LogLevel = Field(default=LogLevel.INFO, description="Logging level")
    log_format: str = Field(default="json", description="Log format (json/text)")
    log_file: Optional[str] = Field(default=None, description="Log file path")


class ServiceRegistrySettings(BaseServiceSettings):
    """Configuration for Service Registry"""
    app_name: str = Field(default="MCP Service Registry", description="Service name")
    port: int = Field(default=8000, description="Registry port")
    service_ttl: int = Field(default=300, description="Service registration TTL seconds")


class DataProcessorSettings(BaseServiceSettings):
    """Configuration for Data Processor service"""
    app_name: str = Field(default="MCP Data Processor", description="Service name")
    port: int = Field(default=8001, description="Data processor port")
    max_batch_size: int = Field(default=100, description="Maximum batch processing size")
    registry_url: str = Field(default="http://localhost:8000", description="Service registry URL")


def get_service_config(service_name: str) -> BaseServiceSettings:
    """Factory function to get appropriate configuration for a service."""
    config_map = {
        "service_registry": ServiceRegistrySettings,
        "data_processor": DataProcessorSettings,
    }
    
    if service_name not in config_map:
        raise ValueError(f"Unknown service: {service_name}. Available: {list(config_map.keys())}")
    
    return config_map[service_name]()


def is_development() -> bool:
    """Check if running in development environment"""
    import os
    return os.getenv("ENVIRONMENT", "development").lower() == "development"

def is_production() -> bool:
    """Check if running in production environment"""
    import os
    return os.getenv("ENVIRONMENT", "development").lower() == "production"
