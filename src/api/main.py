from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Import routers (com tratamento de erro)
try:
    from app.api.data_input import router as data_input_router
    DATA_INPUT_AVAILABLE = True
except ImportError:
    try:
        from src.api.data_input import router as data_input_router
        DATA_INPUT_AVAILABLE = True
    except ImportError:
        DATA_INPUT_AVAILABLE = False
        data_input_router = None

app = FastAPI(
    title="LLM Knowledge Summarizer",
    description="Enterprise-grade summarization platform with Weaviate RAG and MCP services",
    version="0.1.0",
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify allowed origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers (só se disponível)
if DATA_INPUT_AVAILABLE and data_input_router:
    app.include_router(data_input_router, prefix="", tags=["Data Input"])

@app.get("/")
async def root():
    return {
        "message": "LLM Knowledge Summarizer API - Phase 3: Data Input Layer",
        "version": "0.1.0",
        "status": "running",
        "docs": "/docs",
        "features": [
            "File upload and validation",
            "MCP service integration", 
            "Real-time processing status",
            "Business data type support",
            "Rate limiting and security"
        ],
        "endpoints": {
            "upload": "/api/v1/data-input/upload",
            "bulk_upload": "/api/v1/data-input/upload/bulk",
            "health": "/api/v1/data-input/health",
            "config": "/api/v1/data-input/config"
        }
    }


@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "llm-knowledge-summarizer", "phase": "3-data-input"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8001)
