"""
Flyte Configuration for LLM Knowledge Summarizer

This module contains configuration settings for Flyte workflows
and integration with the knowledge summarization system.
"""

import os
from flytekit import ImageSpec, Resources

# Docker image specification for Flyte tasks
custom_image = ImageSpec(
    name="llm-knowledge-summarizer",
    python_version="3.11",
    packages=[
        "transformers",
        "torch", 
        "weaviate-client",
        "fastapi",
        "grpcio",
        "grpcio-tools",
        "pandas",
        "numpy",
        "scikit-learn",
        "openai",
        "anthropic"
    ],
    registry="your-registry.com",  # Replace with your container registry
    base_image="python:3.11-slim"
)

# Resource configurations
SMALL_TASK_RESOURCES = Resources(
    cpu="500m",
    mem="1Gi"
)

MEDIUM_TASK_RESOURCES = Resources(
    cpu="1000m", 
    mem="2Gi"
)

LARGE_TASK_RESOURCES = Resources(
    cpu="2000m",
    mem="4Gi"
)

# Environment-specific configurations
FLYTE_CONFIG = {
    "development": {
        "flyte_host": "localhost:30081",
        "insecure": True,
        "console_endpoint": "http://localhost:30081/console"
    },
    "staging": {
        "flyte_host": "flyte.staging.example.com",
        "insecure": False,
        "console_endpoint": "https://flyte.staging.example.com/console"
    },
    "production": {
        "flyte_host": "flyte.prod.example.com", 
        "insecure": False,
        "console_endpoint": "https://flyte.prod.example.com/console"
    }
}

# Default environment
DEFAULT_ENV = os.getenv("FLYTE_ENV", "development")

def get_flyte_config(env: str = None) -> dict:
    """
    Get Flyte configuration for specified environment.
    
    Args:
        env: Environment name (development, staging, production)
        
    Returns:
        Configuration dictionary for the environment
    """
    if env is None:
        env = DEFAULT_ENV
        
    return FLYTE_CONFIG.get(env, FLYTE_CONFIG["development"])

# Secret configurations
SECRET_GROUPS = {
    "llm": ["api_key", "model_endpoint"],
    "database": ["connection_string", "username", "password"],
    "storage": ["access_key", "secret_key", "bucket_name"]
}

# Workflow execution settings
WORKFLOW_SETTINGS = {
    "max_parallelism": 10,
    "default_timeout": "30m",
    "retry_attempts": 3,
    "cache_enabled": True,
    "cache_version": "1.0"
}
