from functools import lru_cache
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # Service host/ports (override via env)
    DATA_PROCESSOR_HOST: str = "data-processor"
    DATA_PROCESSOR_PORT: int = 8101

    RAG_CONTEXT_HOST: str = "rag-context"
    RAG_CONTEXT_PORT: int = 8102

    LLM_SUMMARIZER_HOST: str = "llm-summarizer"
    LLM_SUMMARIZER_PORT: int = 8103

    QUALITY_EVALUATOR_HOST: str = "quality-evaluator"
    QUALITY_EVALUATOR_PORT: int = 8104

    SERVICE_REGISTRY_HOST: str = "service-registry"
    SERVICE_REGISTRY_PORT: int = 8199

    API_GATEWAY_HOST: str = "api-gateway"
    API_GATEWAY_PORT: int = 8000

    # General
    LOG_LEVEL: str = "INFO"
    ENVIRONMENT: str = "local"

    class Config:
        case_sensitive = True

@lru_cache()
def get_settings() -> Settings:
    return Settings()
