"""
MCP Service Configuration Settings
==================================

This file defines configuration settings for all MCP services.
Uses pydantic-settings for environment variable management and validation.

Key features:
- Environment-based configuration (dev/staging/prod)
- Type validation for all settings
- Default values with override capability
- Centralized configuration management
- Docker-friendly environment variables
"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, validator
from pydantic_settings import BaseSettings
from enum import Enum
import os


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


# ============================================================================
# BASE CONFIGURATION
# ============================================================================

class BaseServiceSettings(BaseSettings):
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
    
    # Health checks
    health_check_timeout: int = Field(default=30, description="Health check timeout seconds")
    health_check_interval: int = Field(default=60, description="Health check interval seconds")
    
    # Request handling
    request_timeout: int = Field(default=300, description="Request timeout seconds")
    max_request_size: int = Field(default=10485760, description="Max request size bytes (10MB)")
    
    # Security
    api_key: Optional[str] = Field(default=None, description="API key for authentication")
    cors_origins: List[str] = Field(default=["*"], description="CORS allowed origins")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# ============================================================================
# SERVICE REGISTRY CONFIGURATION
# ============================================================================

class ServiceRegistrySettings(BaseServiceSettings):
    """Configuration for Service Registry"""
    
    app_name: str = Field(default="MCP Service Registry", description="Service name")
    port: int = Field(default=8000, description="Registry port")
    
    # Registry-specific settings
    service_ttl: int = Field(default=300, description="Service registration TTL seconds")
    cleanup_interval: int = Field(default=60, description="Cleanup expired services interval")
    max_services: int = Field(default=100, description="Maximum registered services")
    
    # Storage
    storage_type: str = Field(default="memory", description="Storage backend (memory/redis)")
    redis_url: Optional[str] = Field(default=None, description="Redis connection URL")
    
    class Config:
        env_prefix = "REGISTRY_"


# ============================================================================
# DATA PROCESSOR CONFIGURATION
# ============================================================================

class DataProcessorSettings(BaseServiceSettings):
    """Configuration for Data Processor service"""
    
    app_name: str = Field(default="MCP Data Processor", description="Service name")
    port: int = Field(default=8001, description="Data processor port")
    
    # Processing settings
    max_batch_size: int = Field(default=100, description="Maximum batch processing size")
    processing_timeout: int = Field(default=600, description="Data processing timeout seconds")
    validation_strict: bool = Field(default=True, description="Strict validation mode")
    
    # Quality thresholds
    min_quality_score: float = Field(default=0.7, description="Minimum acceptable quality score")
    auto_enrichment: bool = Field(default=True, description="Enable automatic data enrichment")
    
    # External dependencies
    registry_url: str = Field(default="http://localhost:8000", description="Service registry URL")
    
    class Config:
        env_prefix = "DATA_PROCESSOR_"


# ============================================================================
# RAG CONTEXT CONFIGURATION  
# ============================================================================

class RAGContextSettings(BaseServiceSettings):
    """Configuration for RAG Context service"""
    
    app_name: str = Field(default="MCP RAG Context", description="Service name")
    port: int = Field(default=8002, description="RAG context port")
    
    # Vector database settings
    vector_db_type: str = Field(default="weaviate", description="Vector database type")
    vector_db_url: str = Field(default="http://localhost:8080", description="Vector database URL")
    vector_db_api_key: Optional[str] = Field(default=None, description="Vector database API key")
    
    # Embedding settings
    embedding_model: str = Field(default="sentence-transformers/all-MiniLM-L6-v2", description="Embedding model")
    embedding_dimensions: int = Field(default=384, description="Embedding vector dimensions")
    batch_size: int = Field(default=32, description="Embedding batch size")
    
    # Search settings
    default_limit: int = Field(default=10, description="Default search result limit")
    max_limit: int = Field(default=100, description="Maximum search result limit")
    similarity_threshold: float = Field(default=0.7, description="Default similarity threshold")
    
    # External dependencies
    registry_url: str = Field(default="http://localhost:8000", description="Service registry URL")
    
    class Config:
        env_prefix = "RAG_"


# ============================================================================
# LLM SUMMARIZER CONFIGURATION
# ============================================================================

class LLMSummarizerSettings(BaseServiceSettings):
    """Configuration for LLM Summarizer service"""
    
    app_name: str = Field(default="MCP LLM Summarizer", description="Service name")
    port: int = Field(default=8003, description="LLM summarizer port")
    
    # LLM settings
    llm_provider: str = Field(default="openai", description="LLM provider (openai/anthropic/local)")
    llm_model: str = Field(default="gpt-3.5-turbo", description="LLM model name")
    llm_api_key: Optional[str] = Field(default=None, description="LLM API key")
    llm_base_url: Optional[str] = Field(default=None, description="Custom LLM base URL")
    
    # Generation settings
    max_tokens: int = Field(default=2000, description="Maximum tokens per summary")
    temperature: float = Field(default=0.3, description="LLM temperature (0.0-1.0)")
    top_p: float = Field(default=0.9, description="LLM top-p sampling")
    
    # Summary settings
    default_summary_length: int = Field(default=500, description="Default summary length in words")
    max_input_tokens: int = Field(default=8000, description="Maximum input tokens")
    
    # External dependencies
    registry_url: str = Field(default="http://localhost:8000", description="Service registry URL")
    
    class Config:
        env_prefix = "LLM_"


# ============================================================================
# QUALITY EVALUATOR CONFIGURATION
# ============================================================================

class QualityEvaluatorSettings(BaseServiceSettings):
    """Configuration for Quality Evaluator service"""
    
    app_name: str = Field(default="MCP Quality Evaluator", description="Service name")
    port: int = Field(default=8004, description="Quality evaluator port")
    
    # Quality evaluation settings
    default_metrics: List[str] = Field(
        default=["completeness", "accuracy", "consistency", "timeliness"],
        description="Default quality metrics to evaluate"
    )
    quality_thresholds: Dict[str, float] = Field(
        default={
            "completeness": 0.8,
            "accuracy": 0.9,
            "consistency": 0.85,
            "timeliness": 0.7
        },
        description="Quality metric thresholds"
    )
    
    # ML model settings (if using ML for quality assessment)
    use_ml_scoring: bool = Field(default=False, description="Use ML models for quality scoring")
    ml_model_path: Optional[str] = Field(default=None, description="ML model file path")
    
    # External dependencies
    registry_url: str = Field(default="http://localhost:8000", description="Service registry URL")
    
    class Config:
        env_prefix = "QUALITY_"


# ============================================================================
# API GATEWAY CONFIGURATION
# ============================================================================

class APIGatewaySettings(BaseServiceSettings):
    """Configuration for API Gateway service"""
    
    app_name: str = Field(default="MCP API Gateway", description="Service name")
    port: int = Field(default=8005, description="API gateway port")
    
    # Gateway settings
    rate_limit_requests: int = Field(default=1000, description="Rate limit requests per minute")
    rate_limit_window: int = Field(default=60, description="Rate limit window seconds")
    timeout_seconds: int = Field(default=300, description="Service call timeout")
    
    # Load balancing
    load_balancer_strategy: str = Field(default="round_robin", description="Load balancing strategy")
    circuit_breaker_enabled: bool = Field(default=True, description="Enable circuit breaker")
    circuit_breaker_threshold: int = Field(default=5, description="Circuit breaker failure threshold")
    
    # Caching
    cache_enabled: bool = Field(default=True, description="Enable response caching")
    cache_ttl: int = Field(default=300, description="Cache TTL seconds")
    
    # External dependencies
    registry_url: str = Field(default="http://localhost:8000", description="Service registry URL")
    
    class Config:
        env_prefix = "GATEWAY_"


# ============================================================================
# CONFIGURATION FACTORY
# ============================================================================

def get_service_config(service_name: str) -> BaseServiceSettings:
    """
    Factory function to get appropriate configuration for a service.
    
    Args:
        service_name: Name of the service
        
    Returns:
        Appropriate configuration object
        
    Raises:
        ValueError: If service name is not recognized
    """
    config_map = {
        "service_registry": ServiceRegistrySettings,
        "data_processor": DataProcessorSettings,
        "rag_context": RAGContextSettings,
        "llm_summarizer": LLMSummarizerSettings,
        "quality_evaluator": QualityEvaluatorSettings,
        "api_gateway": APIGatewaySettings,
    }
    
    if service_name not in config_map:
        raise ValueError(f"Unknown service: {service_name}. Available: {list(config_map.keys())}")
    
    return config_map[service_name]()


# ============================================================================
# ENVIRONMENT HELPERS
# ============================================================================

def is_development() -> bool:
    """Check if running in development environment"""
    return os.getenv("ENVIRONMENT", "development").lower() == "development"

def is_production() -> bool:
    """Check if running in production environment"""
    return os.getenv("ENVIRONMENT", "development").lower() == "production"

def get_service_url(service_name: str, config: BaseServiceSettings) -> str:
    """Generate service URL from configuration"""
    return f"http://{config.host}:{config.port}"
