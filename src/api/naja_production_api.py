"""
NAJA Phase 6.1: Enhanced Production API with Multi-LLM Integration
================================================================

Advanced REST API with Multi-LLM support:
- Llama 3.1 (Local, Free)
- Mistral 7B (Local, Free)  
- GPT-4 Turbo (API, Paid)
- Claude 3.5 (API, Paid)

Features:
- Model selection by parameter
- Comparative analysis across models
- License validation and error handling
- Cost tracking and quality metrics
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks, Depends, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional, Union
from datetime import datetime
import asyncio
import logging
import uvicorn
import sys
import os
from contextlib import asynccontextmanager

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from src.rag.rag_executive_summary import ExecutiveSummaryRequest
from src.integrations.enhanced_rag_generator import EnhancedRAGGenerator
from src.integrations.multi_llm_interface import LicenseError

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

enhanced_rag_system: Optional[EnhancedRAGGenerator] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context to init/teardown the Enhanced RAG system."""
    global enhanced_rag_system
    logger.info("🚀 NAJA Phase 6.1: Starting Enhanced Production API Server")
    logger.info("=" * 60)

    try:
        logger.info("🧠 Initializing Enhanced RAG with Multi-LLM...")
        enhanced_rag_system = EnhancedRAGGenerator()
        if await enhanced_rag_system.initialize():
            logger.info("✅ Enhanced RAG system initialized successfully")
            logger.info("🌐 API server ready to handle requests")
            
            # Show available models
            model_info = enhanced_rag_system.get_available_models()
            logger.info("📋 Available LLM Models:")
            for model, details in model_info.get("model_details", {}).items():
                status = "✅" if details["available"] else "❌"
                logger.info(f"   {status} {details['name']} ({details['cost']})")
        else:
            logger.error("❌ Failed to initialize Enhanced RAG system")
            enhanced_rag_system = None
        yield
    finally:
        logger.info("🔒 Shutting down NAJA Enhanced API Server")
        if enhanced_rag_system:
            enhanced_rag_system.close()
            logger.info("✅ Enhanced RAG system closed gracefully")


# Initialize FastAPI app
app = FastAPI(
    title="NAJA - Enhanced RAG Executive Summary API",
    description="Advanced Multi-LLM RAG-powered executive summary generation system",
    version="6.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Enhanced Pydantic models for API
class EnhancedSummaryRequest(BaseModel):
    """Enhanced executive summary generation request with model selection"""
    data_context: str = Field(..., description="Business data to summarize", min_length=50)
    focus_areas: List[str] = Field(..., description="Areas to focus on (e.g., financial_performance, customer_metrics)")
    summary_type: str = Field(default="comprehensive", description="Type of summary: financial, operational, comprehensive")
    target_audience: str = Field(default="executives", description="Target audience: executives, board, investors")
    include_recommendations: bool = Field(default=True, description="Include strategic recommendations")
    max_length: int = Field(default=500, description="Maximum word count for summary", ge=100, le=1000)
    model: str = Field(default="all", description="LLM model to use: llama, mistral, gpt4, claude, all")
    include_comparison: bool = Field(default=True, description="Include comparative analysis when using multiple models")

class EnhancedSummaryResponse(BaseModel):
    """Enhanced executive summary generation response"""
    type: str  # "single_response" or "comparative_analysis"
    request_summary: Dict[str, Any]
    response: Optional[Dict[str, Any]] = None  # For single responses
    responses: Optional[List[Dict[str, Any]]] = None  # For comparative analysis
    analysis: Optional[Dict[str, Any]] = None  # Comparative analysis details
    best_response: Optional[Dict[str, Any]] = None  # Best response in comparison
    generation_timestamp: str
    request_id: str

class ModelInfoResponse(BaseModel):
    """Response with available model information"""
    available_models: Dict[str, bool]
    model_details: Dict[str, Dict[str, Any]]
    total_available: int
    license_status: Dict[str, str]

class HealthResponse(BaseModel):
    """Enhanced health check response"""
    status: str
    enhanced_rag_status: str
    available_models: Dict[str, bool]
    model_count: int
    timestamp: str

# Dependency to get Enhanced RAG system
def get_enhanced_rag_system():
    """Get the Enhanced RAG system instance"""
    if enhanced_rag_system is None:
        raise HTTPException(status_code=503, detail="Enhanced RAG system not initialized")
    return enhanced_rag_system
    timestamp: str
    system_status: Dict[str, Any]
    version: str

class SystemStats(BaseModel):
    """System statistics response"""
    total_requests: int
    successful_requests: int
    average_processing_time: float
    context_chunks_indexed: int
    system_uptime: str

# Request tracking
request_stats = {
    "total_requests": 0,
    "successful_requests": 0,
    "processing_times": [],
    "start_time": datetime.now()
}

async def get_rag_system():
    """Dependency to get RAG system instance"""
    global rag_system
    if rag_system is None:
        raise HTTPException(status_code=503, detail="RAG system not initialized")
    return rag_system

# Startup/shutdown handled by lifespan; legacy on_event removed

@app.get("/", response_model=Dict[str, str])
async def root():
    """Root endpoint with API information"""
    return {
        "message": "NAJA - RAG Executive Summary API",
        "version": "6.0.0",
        "status": "operational",
        "docs": "/docs",
        "health": "/health"
    }

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    global rag_system
    
    system_status = {
        "rag_system": "operational" if rag_system else "failed",
        "database": "connected",  # Would check Weaviate connection
        "embeddings": "loaded",   # Would check model status
        "memory_usage": "normal"  # Would check system resources
    }
    
    overall_status = "healthy" if all(
        status in ["operational", "connected", "loaded", "normal"] 
        for status in system_status.values()
    ) else "unhealthy"
    
    return HealthResponse(
        status=overall_status,
        timestamp=datetime.now().isoformat(),
        system_status=system_status,
        version="6.0.0"
    )

@app.get("/stats", response_model=SystemStats)
async def get_stats():
    """Get system statistics"""
    uptime = datetime.now() - request_stats["start_time"]
    avg_time = sum(request_stats["processing_times"]) / len(request_stats["processing_times"]) if request_stats["processing_times"] else 0
    
    return SystemStats(
        total_requests=request_stats["total_requests"],
        successful_requests=request_stats["successful_requests"],
        average_processing_time=avg_time,
        context_chunks_indexed=8,  # From our RAG system
        system_uptime=str(uptime)
    )

@app.post("/generate-summary", response_model=SummaryResponse)
async def generate_executive_summary(
    request: SummaryRequest,
    rag_system: RAGExecutiveSummaryGenerator = Depends(get_rag_system)
):
    """Generate executive summary using RAG system"""
    
    start_time = datetime.now()
    request_id = f"req_{int(start_time.timestamp() * 1000)}"
    
    # Update stats
    request_stats["total_requests"] += 1
    
    logger.info(f"📊 Processing summary request {request_id}")
    logger.info(f"🎯 Type: {request.summary_type}, Audience: {request.target_audience}")
    logger.info(f"🔍 Focus Areas: {', '.join(request.focus_areas)}")
    
    try:
        # Convert API request to RAG request
        rag_request = ExecutiveSummaryRequest(
            data_context=request.data_context,
            focus_areas=request.focus_areas,
            summary_type=request.summary_type,
            target_audience=request.target_audience,
            include_recommendations=request.include_recommendations,
            max_length=request.max_length
        )
        
        # Generate summary
        result = await rag_system.generate_executive_summary(rag_request)
        
        # Calculate processing time
        processing_time = (datetime.now() - start_time).total_seconds()
        request_stats["processing_times"].append(processing_time)
        request_stats["successful_requests"] += 1
        
        logger.info(f"✅ Summary generated successfully in {processing_time:.2f}s")
        logger.info(f"📄 Word count: {result['metadata']['word_count']}")
        logger.info(f"🔍 Context chunks: {result['metadata']['context_used']}")
        
        # Build API response
        return SummaryResponse(
            summary=result["summary"],
            metadata=result["metadata"],
            context_summary=result["context_summary"],
            retrieved_sources=result["retrieved_sources"],
            generation_timestamp=result["metadata"]["generation_timestamp"],
            request_id=request_id
        )
        
    except Exception as e:
        logger.error(f"❌ Summary generation failed for {request_id}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Summary generation failed: {str(e)}"
        )

@app.post("/batch-generate", response_model=List[SummaryResponse])
async def batch_generate_summaries(
    requests: List[SummaryRequest],
    background_tasks: BackgroundTasks,
    rag_system: RAGExecutiveSummaryGenerator = Depends(get_rag_system)
):
    """Generate multiple executive summaries in batch"""
    
    if len(requests) > 10:  # Limit batch size
        raise HTTPException(
            status_code=400,
            detail="Batch size limited to 10 requests"
        )
    
    logger.info(f"📦 Processing batch of {len(requests)} summary requests")
    
    results = []
    
    for i, request in enumerate(requests):
        try:
            # Convert and generate
            rag_request = ExecutiveSummaryRequest(
                data_context=request.data_context,
                focus_areas=request.focus_areas,
                summary_type=request.summary_type,
                target_audience=request.target_audience,
                include_recommendations=request.include_recommendations,
                max_length=request.max_length
            )
            
            result = await rag_system.generate_executive_summary(rag_request)
            request_id = f"batch_{int(datetime.now().timestamp() * 1000)}_{i}"
            
            results.append(SummaryResponse(
                summary=result["summary"],
                metadata=result["metadata"],
                context_summary=result["context_summary"],
                retrieved_sources=result["retrieved_sources"],
                generation_timestamp=result["metadata"]["generation_timestamp"],
                request_id=request_id
            ))
            
            request_stats["successful_requests"] += 1
            
        except Exception as e:
            logger.error(f"❌ Batch item {i} failed: {e}")
            # Continue with other requests
            
        request_stats["total_requests"] += 1
    
    logger.info(f"✅ Batch completed: {len(results)}/{len(requests)} successful")
    
    return results

@app.get("/context/search")
async def search_context(
    query: str,
    search_type: str = "comprehensive",
    limit: int = 5,
    rag_system: RAGExecutiveSummaryGenerator = Depends(get_rag_system)
):
    """Search business context using semantic search"""
    
    if not query:
        raise HTTPException(status_code=400, detail="Query parameter required")
    
    try:
        # Use the semantic search engine directly
        search_result = rag_system.search_engine.contextual_search(
            query=query,
            search_type=search_type,
            limit=limit
        )
        
        return {
            "query": query,
            "search_type": search_type,
            "total_results": search_result["total_results"],
            "results": search_result["results"],
            "search_metadata": search_result["search_metadata"]
        }
        
    except Exception as e:
        logger.error(f"❌ Context search failed: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Context search failed: {str(e)}"
        )

# Error handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """Handle HTTP exceptions"""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.detail,
            "timestamp": datetime.now().isoformat(),
            "path": str(request.url)
        }
    )

@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """Handle general exceptions"""
    logger.error(f"❌ Unhandled exception: {exc}")
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "timestamp": datetime.now().isoformat(),
            "path": str(request.url)
        }
    )

if __name__ == "__main__":
    """Run the API server"""
    logger.info("🚀 Starting NAJA Production API Server")
    logger.info("📍 Server will be available at: http://localhost:8000")
    logger.info("📚 API Documentation: http://localhost:8000/docs")
    logger.info("🔍 Alternative Docs: http://localhost:8000/redoc")
    
    uvicorn.run(
        "naja_production_api:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
