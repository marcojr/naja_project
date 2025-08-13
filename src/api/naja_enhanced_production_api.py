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


# API Endpoints

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Enhanced health check endpoint with model availability"""
    try:
        if enhanced_rag_system is None:
            return HealthResponse(
                status="unhealthy",
                enhanced_rag_status="not_initialized",
                available_models={},
                model_count=0,
                timestamp=datetime.now().isoformat()
            )
        
        model_info = enhanced_rag_system.get_available_models()
        available_models = model_info.get("available_models", {})
        model_count = sum(available_models.values())
        
        return HealthResponse(
            status="healthy" if model_count > 0 else "degraded",
            enhanced_rag_status="operational" if model_count > 0 else "limited",
            available_models=available_models,
            model_count=model_count,
            timestamp=datetime.now().isoformat()
        )
        
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return HealthResponse(
            status="unhealthy",
            enhanced_rag_status="error",
            available_models={},
            model_count=0,
            timestamp=datetime.now().isoformat()
        )


@app.get("/models", response_model=ModelInfoResponse)
async def get_model_info(
    enhanced_rag: EnhancedRAGGenerator = Depends(get_enhanced_rag_system)
):
    """Get detailed information about available LLM models"""
    try:
        model_info = enhanced_rag.get_available_models()
        available_models = model_info.get("available_models", {})
        model_details = model_info.get("model_details", {})
        
        # Create license status summary
        license_status = {}
        for model_key, details in model_details.items():
            if details["license_required"]:
                license_status[model_key] = "licensed" if details["available"] else "unlicensed"
            else:
                license_status[model_key] = "free"
        
        return ModelInfoResponse(
            available_models=available_models,
            model_details=model_details,
            total_available=sum(available_models.values()),
            license_status=license_status
        )
        
    except Exception as e:
        logger.error(f"Model info retrieval failed: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve model information: {str(e)}")


@app.post("/generate-summary", response_model=EnhancedSummaryResponse)
async def generate_executive_summary(
    request: EnhancedSummaryRequest,
    enhanced_rag: EnhancedRAGGenerator = Depends(get_enhanced_rag_system)
):
    """
    Generate executive summary with Enhanced Multi-LLM system
    
    Supports model selection:
    - llama: Llama 3.1 (local, free)
    - mistral: Mistral 7B (local, free)  
    - gpt4: GPT-4 Turbo (API, paid)
    - claude: Claude 3.5 (API, paid)
    - all: Comparative analysis with all available models
    """
    request_id = f"req_{int(asyncio.get_event_loop().time() * 1000)}"
    logger.info(f"🎯 Executive summary request {request_id}")
    logger.info(f"   Model: {request.model}")
    logger.info(f"   Focus: {', '.join(request.focus_areas)}")
    logger.info(f"   Audience: {request.target_audience}")
    
    try:
        # Create ExecutiveSummaryRequest for the Enhanced RAG
        rag_request = ExecutiveSummaryRequest(
            data_context=request.data_context,
            focus_areas=request.focus_areas,
            summary_type=request.summary_type,
            target_audience=request.target_audience,
            include_recommendations=request.include_recommendations,
            max_length=request.max_length
        )
        
        # Generate summary with selected model(s)
        result = await enhanced_rag.generate_executive_summary(
            rag_request, 
            request.model,
            request.include_comparison
        )
        
        # Format response
        response = EnhancedSummaryResponse(
            type=result["type"],
            request_summary=result["request_summary"],
            generation_timestamp=datetime.now().isoformat(),
            request_id=request_id
        )
        
        if result["type"] == "single_response":
            response.response = result["response"]
        elif result["type"] == "comparative_analysis":
            response.responses = result["responses"]
            response.analysis = result["analysis"]
            response.best_response = result["best_response"]
        
        logger.info(f"✅ Executive summary generated successfully for {request_id}")
        return response
        
    except LicenseError as e:
        logger.error(f"❌ License error for {request_id}: {e}")
        raise HTTPException(
            status_code=402,  # Payment Required
            detail=f"Model '{request.model}' requires API license: {str(e)}"
        )
    except ValueError as e:
        logger.error(f"❌ Invalid request for {request_id}: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"❌ Generation failed for {request_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Summary generation failed: {str(e)}")


@app.post("/compare-models")
async def compare_models_endpoint(
    request: EnhancedSummaryRequest,
    enhanced_rag: EnhancedRAGGenerator = Depends(get_enhanced_rag_system)
):
    """
    Force comparative analysis across all available models.
    Useful for A/B testing and quality evaluation.
    """
    request_id = f"comp_{int(asyncio.get_event_loop().time() * 1000)}"
    logger.info(f"🔄 Model comparison request {request_id}")
    
    try:
        # Force all models comparison
        request.model = "all"
        request.include_comparison = True
        
        # Create ExecutiveSummaryRequest
        rag_request = ExecutiveSummaryRequest(
            data_context=request.data_context,
            focus_areas=request.focus_areas,
            summary_type=request.summary_type,
            target_audience=request.target_audience,
            include_recommendations=request.include_recommendations,
            max_length=request.max_length
        )
        
        # Generate comparative analysis
        result = await enhanced_rag.generate_executive_summary(rag_request, "all", True)
        
        if result["type"] != "comparative_analysis":
            raise HTTPException(status_code=500, detail="Failed to generate comparative analysis")
        
        # Add comparison metadata
        comparison_metadata = {
            "request_id": request_id,
            "timestamp": datetime.now().isoformat(),
            "models_compared": result["analysis"]["models_tested"],
            "best_model": result["analysis"]["best_model"],
            "total_cost": result["analysis"]["total_cost"],
            "average_quality": result["analysis"]["average_quality"]
        }
        
        result["comparison_metadata"] = comparison_metadata
        
        logger.info(f"✅ Model comparison completed for {request_id}")
        logger.info(f"   Models tested: {result['analysis']['models_tested']}")
        logger.info(f"   Best model: {result['analysis']['best_model']}")
        
        return result
        
    except Exception as e:
        logger.error(f"❌ Model comparison failed for {request_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Model comparison failed: {str(e)}")


@app.post("/batch-generate")
async def batch_generate_summaries(
    requests: List[EnhancedSummaryRequest],
    max_concurrent: int = Query(default=3, ge=1, le=10),
    enhanced_rag: EnhancedRAGGenerator = Depends(get_enhanced_rag_system)
):
    """
    Generate multiple executive summaries concurrently.
    Supports different models for each request.
    """
    batch_id = f"batch_{int(asyncio.get_event_loop().time() * 1000)}"
    logger.info(f"📦 Batch generation request {batch_id}")
    logger.info(f"   Requests: {len(requests)}")
    logger.info(f"   Max concurrent: {max_concurrent}")
    
    if len(requests) > 20:
        raise HTTPException(status_code=400, detail="Maximum 20 requests per batch")
    
    async def process_single_request(req: EnhancedSummaryRequest, index: int):
        """Process a single request in the batch"""
        try:
            req_id = f"{batch_id}_{index}"
            logger.info(f"   Processing {req_id} with model: {req.model}")
            
            rag_request = ExecutiveSummaryRequest(
                data_context=req.data_context,
                focus_areas=req.focus_areas,
                summary_type=req.summary_type,
                target_audience=req.target_audience,
                include_recommendations=req.include_recommendations,
                max_length=req.max_length
            )
            
            result = await enhanced_rag.generate_executive_summary(
                rag_request, req.model, req.include_comparison
            )
            
            return {
                "index": index,
                "success": True,
                "result": result,
                "request_id": req_id
            }
            
        except Exception as e:
            logger.error(f"❌ Batch item {index} failed: {e}")
            return {
                "index": index,
                "success": False,
                "error": str(e),
                "request_id": f"{batch_id}_{index}"
            }
    
    try:
        # Process requests with concurrency limit
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def bounded_process(req, index):
            async with semaphore:
                return await process_single_request(req, index)
        
        # Execute batch processing
        results = await asyncio.gather(*[
            bounded_process(req, i) for i, req in enumerate(requests)
        ])
        
        # Compile batch results
        successful = [r for r in results if r["success"]]
        failed = [r for r in results if not r["success"]]
        
        batch_summary = {
            "batch_id": batch_id,
            "total_requests": len(requests),
            "successful": len(successful),
            "failed": len(failed),
            "completion_timestamp": datetime.now().isoformat()
        }
        
        logger.info(f"✅ Batch {batch_id} completed: {len(successful)}/{len(requests)} successful")
        
        return {
            "batch_summary": batch_summary,
            "results": results
        }
        
    except Exception as e:
        logger.error(f"❌ Batch processing failed for {batch_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Batch processing failed: {str(e)}")


# Development and testing endpoints
@app.get("/test-models")
async def test_all_models(
    enhanced_rag: EnhancedRAGGenerator = Depends(get_enhanced_rag_system)
):
    """
    Test endpoint to quickly check all models with sample data.
    Useful for development and debugging.
    """
    test_data = """
    Q3 2024 Performance:
    - Revenue: $18.5M (+22% YoY)
    - New Customers: +380 (+15% QoQ)
    - Customer Churn: 2.8% (-0.9pp)
    - EBITDA: $5.2M (28% margin)
    """
    
    test_request = ExecutiveSummaryRequest(
        data_context=test_data,
        focus_areas=["financial_performance", "customer_metrics"],
        summary_type="comprehensive", 
        target_audience="executives"
    )
    
    try:
        result = await enhanced_rag.generate_executive_summary(test_request, "all", True)
        
        return {
            "test_status": "success",
            "models_tested": result["analysis"]["models_tested"] if result["type"] == "comparative_analysis" else 1,
            "best_model": result["analysis"]["best_model"] if result["type"] == "comparative_analysis" else "single",
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        return {
            "test_status": "failed",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }


if __name__ == "__main__":
    # For development
    uvicorn.run(
        "naja_enhanced_production_api:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
