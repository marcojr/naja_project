"""
Simple API for Phase 9 Testing
==============================

API simplificada para testes da Fase 9
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from typing import Dict, Any
import logging

logger = logging.getLogger(__name__)

# Criar app simplificada
app = FastAPI(
    title="Simple API - Phase 9",
    description="API simplificada para testes da Fase 9",
    version="9.0.0"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Simple API for Phase 9 Testing",
        "version": "9.0.0",
        "status": "operational",
        "phase": 9
    }

@app.get("/health")
async def health():
    """Health check endpoint"""
    try:
        # Verificar componentes MLOps
        from src.mlops.basic_monitor import BasicMonitor
        monitor = BasicMonitor()
        health_status = monitor.health_check()
        
        return {
            "status": "healthy",
            "api_version": "9.0.0",
            "mlops_health": health_status.get("overall_status", "unknown"),
            "timestamp": health_status.get("timestamp"),
            "components_healthy": len([
                check for check in health_status.get("checks", {}).values()
                if check.get("healthy", False)
            ])
        }
    except Exception as e:
        return {
            "status": "partial",
            "api_version": "9.0.0",
            "error": str(e),
            "note": "API functional but MLOps health check failed"
        }

@app.post("/rag/search")
async def rag_search(request: Dict[str, Any]):
    """RAG search endpoint"""
    try:
        query = request.get("query", "")
        limit = request.get("limit", 5)
        
        if not query:
            raise HTTPException(status_code=400, detail="Query parameter is required")
        
        # Simular busca RAG
        results = []
        for i in range(min(limit, 10)):
            results.append({
                "id": f"result_{i}",
                "content": f"Search result {i+1} for query: '{query}'",
                "score": round(0.95 - (i * 0.05), 2),
                "metadata": {
                    "source": f"document_{i+1}",
                    "type": "text",
                    "relevance": "high" if i < 3 else "medium"
                }
            })
        
        logger.info(f"RAG search completed: '{query}' -> {len(results)} results")
        
        return {
            "success": True,
            "query": query,
            "results": results,
            "total_results": len(results),
            "response_time_ms": 150 + (len(results) * 10)  # Simulated response time
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"RAG search error: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@app.get("/analytics/summary")
async def analytics_summary():
    """Analytics summary endpoint"""
    return {
        "total_queries": 156,
        "successful_queries": 148,
        "success_rate": 0.949,
        "avg_response_time_ms": 245,
        "total_documents": 1240,
        "active_models": 3,
        "system_uptime_hours": 72.5
    }

@app.get("/mlops/status")
async def mlops_status():
    """MLOps components status"""
    try:
        # Verificar componentes MLOps individualmente
        components_status = {}
        
        # Model Registry
        try:
            from src.mlops.model_registry import ModelRegistry
            registry = ModelRegistry()
            models = registry.list_models()
            components_status["model_registry"] = {
                "status": "operational",
                "models_count": len(models)
            }
        except Exception as e:
            components_status["model_registry"] = {
                "status": "error",
                "error": str(e)
            }
        
        # Basic Monitor
        try:
            from src.mlops.basic_monitor import BasicMonitor
            monitor = BasicMonitor()
            health = monitor.health_check()
            components_status["basic_monitor"] = {
                "status": "operational",
                "health_status": health.get("overall_status", "unknown"),
                "active_checks": len(health.get("checks", {}))
            }
        except Exception as e:
            components_status["basic_monitor"] = {
                "status": "error",
                "error": str(e)
            }
        
        # Calcular status geral
        operational_count = sum(1 for comp in components_status.values() 
                              if comp.get("status") == "operational")
        total_count = len(components_status)
        
        overall_status = "healthy" if operational_count == total_count else "degraded"
        
        return {
            "overall_status": overall_status,
            "components": components_status,
            "operational_components": f"{operational_count}/{total_count}",
            "success_rate": round(operational_count / total_count * 100, 1) if total_count > 0 else 0
        }
        
    except Exception as e:
        logger.error(f"MLOps status check error: {e}")
        return {
            "overall_status": "error",
            "error": str(e),
            "components": {}
        }

@app.get("/docs")
async def custom_docs():
    """Custom docs endpoint"""
    return {
        "message": "API Documentation",
        "endpoints": {
            "/": "Root endpoint with API info",
            "/health": "Health check with MLOps status",
            "/rag/search": "RAG search endpoint (POST)",
            "/analytics/summary": "Analytics summary",
            "/mlops/status": "MLOps components status",
            "/docs": "This documentation"
        },
        "version": "9.0.0",
        "note": "For interactive docs, use /redoc or OpenAPI schema"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
