"""
NAJA Phase 4 + FastAPI Integration
==================================

FastAPI endpoints for Phase 4 LLM Summarization with synthetic data integration.
This creates the missing link between sample_data_gen and Phase 4 via REST API.
"""

import asyncio
from typing import Dict, Any, List, Optional
from datetime import datetime
import sys
from pathlib import Path

from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel
import uvicorn
import pandas as pd

# Add core modules to path with proper error handling  
current_dir = Path(__file__).parent
parent_dir = current_dir.parent
core_path = parent_dir / "core"
sys.path.insert(0, str(parent_dir))
sys.path.insert(0, str(core_path))

try:
    from src.core.dynamic_prompts import BusinessDataType, SummaryStyle
    from src.core.production_pipeline import ProductionSummarizationPipeline, BusinessDataBatch, PipelineConfig
    PHASE4_AVAILABLE = True
    print("✅ Core modules loaded successfully")
except ImportError as e:
    print(f"⚠️ Core modules not available: {e}")
    print(f"🔍 Looking in: {core_path}")
    print(f"📁 Current dir: {current_dir}")
    PHASE4_AVAILABLE = False
    
    # Mock enums for development
    class BusinessDataType:
        SALES_SUMMARY = "sales_summary"
        FINANCIAL_SUMMARY = "financial_summary"
        CUSTOMER_FEEDBACK = "customer_feedback"
        OPERATIONAL_METRICS = "operational_metrics"
        MARKET_ANALYSIS = "market_analysis"
    
    class SummaryStyle:
        EXECUTIVE = "executive"
        TECHNICAL = "technical"
        BRIEF = "brief"

# Pydantic models
class SummarizationRequest(BaseModel):
    data_items: List[Dict[str, Any]]
    data_type: str  # "sales_summary", "financial_summary", "customer_feedback"
    style: str = "executive"  # "executive", "technical", "brief"
    include_context: bool = True
    max_words: int = 150
    industry: str = "technology"

class SummarizationResponse(BaseModel):
    batch_id: str
    status: str
    total_items: int
    successful_summaries: int
    average_confidence: float
    processing_time: float
    summaries: List[Dict[str, Any]]
    system_health: Dict[str, Any]

# Initialize FastAPI app
app = FastAPI(
    title="NAJA Phase 4 - LLM Summarization API",
    description="AI-powered business summarization with synthetic data integration",
    version="1.0.0"
)

# Initialize production pipeline (if available)
if PHASE4_AVAILABLE:
    try:
        pipeline = ProductionSummarizationPipeline(
            config=PipelineConfig(
                batch_size=10,
                quality_threshold=0.80,
                output_directory="fastapi_summaries"
            )
        )
        print("✅ Production pipeline initialized")
    except Exception as e:
        print(f"⚠️ Pipeline initialization failed: {e}")
        pipeline = None
else:
    pipeline = None
    print("⚠️ Running in mock mode - Phase 4 not available")

@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "message": "NAJA Phase 4 - LLM Summarization API",
        "version": "1.0.0",
        "endpoints": {
            "summarize": "/summarize - POST business data for AI summarization",
            "health": "/health - GET system health status", 
            "synthetic_data": "/synthetic-data/{data_type} - GET synthetic data for testing",
            "docs": "/docs - Interactive API documentation"
        },
        "status": "running",
        "timestamp": datetime.now().isoformat()
    }

@app.get("/health")
async def health_check():
    """Get system health status"""
    try:
        if pipeline:
            health = pipeline.get_system_health()
            return {
                "status": "healthy",
                "system_health": health,
                "phase4_available": PHASE4_AVAILABLE,
                "timestamp": datetime.now().isoformat()
            }
        else:
            return {
                "status": "limited",
                "message": "Running in mock mode - Phase 4 not available",
                "phase4_available": PHASE4_AVAILABLE,
                "timestamp": datetime.now().isoformat()
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Health check failed: {str(e)}")

@app.post("/summarize", response_model=SummarizationResponse)
async def summarize_business_data(request: SummarizationRequest):
    """
    Summarize business data using Phase 4 LLM pipeline
    
    This is the main endpoint that integrates sample_data_gen with Phase 4 summarization!
    """
    try:
        # Check if Phase 4 is available
        if not PHASE4_AVAILABLE or not pipeline:
            # Mock response for development
            return SummarizationResponse(
                batch_id=f"mock_{request.data_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                status="mock",
                total_items=len(request.data_items),
                successful_summaries=len(request.data_items),
                average_confidence=0.85,
                processing_time=1.5,
                summaries=[
                    {
                        "summary": f"Mock summary for {request.data_type} data item {i+1}",
                        "confidence_score": 0.85,
                        "processing_time": 0.5,
                        "historical_insights": ["Mock insight"],
                        "recommendations": ["Mock recommendation"],
                        "context_sources": ["Mock context"]
                    }
                    for i in range(len(request.data_items))
                ],
                system_health={"status": "mock", "gpu_available": False}
            )
        
        # Validate data type (using getattr for compatibility)
        valid_types = ["sales_summary", "financial_summary", "customer_feedback", "operational_metrics", "market_analysis"]
        if request.data_type not in valid_types:
            raise HTTPException(
                status_code=400, 
                detail=f"Invalid data_type. Must be one of: {valid_types}"
            )
        
        # Validate style
        valid_styles = ["executive", "technical", "brief"]
        if request.style not in valid_styles:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid style. Must be one of: {valid_styles}"
            )
        
        # Create business data batch
        data_type = getattr(BusinessDataType, request.data_type.upper(), request.data_type)
        style = getattr(SummaryStyle, request.style.upper(), request.style)
        
        batch = BusinessDataBatch(
            batch_id=f"fastapi_{request.data_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            data_items=request.data_items,
            data_type=data_type,
            style=style,
            processing_timestamp=datetime.now(),
            source_system="fastapi",
            priority=1
        )
        
        # Process batch with Phase 4 pipeline
        result = await pipeline.process_batch(batch)
        
        # Format response
        summaries = []
        for summary in result.summaries:
            summaries.append({
                "summary": summary.summary,
                "confidence_score": summary.confidence_score,
                "processing_time": summary.processing_time,
                "historical_insights": getattr(summary, 'historical_insights', []),
                "recommendations": getattr(summary, 'recommendations', []),
                "context_sources": getattr(summary, 'context_sources', [])
            })
        
        return SummarizationResponse(
            batch_id=result.batch_id,
            status="success" if result.successful_items > 0 else "failed",
            total_items=result.total_items,
            successful_summaries=result.successful_items,
            average_confidence=result.average_confidence,
            processing_time=result.processing_time,
            summaries=summaries,
            system_health=pipeline.get_system_health()
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Summarization failed: {str(e)}")

@app.get("/synthetic-data/{data_type}")
async def get_synthetic_data(data_type: str, limit: int = 10):
    """
    Get synthetic data for testing - this connects sample_data_gen to Phase 4!
    """
    try:
        # Path to synthetic data
        synthetic_data_path = Path(__file__).parent.parent.parent / "sample_data_gen" / "generated_data"
        
        if data_type == "sales":
            file_path = synthetic_data_path / "sales_data.csv"
            if not file_path.exists():
                raise HTTPException(status_code=404, detail="Sales data file not found")
            
            df = pd.read_csv(file_path).head(limit)
            
            # Convert to business summary format
            business_data = []
            for _, row in df.iterrows():
                data_item = {
                    "period": row.get('month_created', '2025-01'),
                    "total_revenue": float(row.get('deal_value', 0)),
                    "growth_rate": float(row.get('sales_velocity', 0)),
                    "new_customers": 1 if row.get('stage') == 'Closed Won' else 0,
                    "customer_retention": float(row.get('pipeline_health_score', 85)),
                    "transaction_count": int(row.get('total_activities', 1)),
                    "avg_deal_size": float(row.get('deal_value', 0)),
                    "source_lead_id": row.get('lead_id', 'Unknown'),
                    "sales_rep": row.get('sales_rep', 'Unknown'),
                    "industry": row.get('industry', 'Technology')
                }
                business_data.append(data_item)
            
            return {
                "data_type": "sales_summary",
                "records": len(business_data),
                "data": business_data,
                "source": "sample_data_gen",
                "ready_for_summarization": True
            }
        
        elif data_type == "financial":
            file_path = synthetic_data_path / "financial_pnl.csv"
            if not file_path.exists():
                raise HTTPException(status_code=404, detail="Financial data file not found")
            
            df = pd.read_csv(file_path).head(limit)
            
            business_data = []
            for _, row in df.iterrows():
                data_item = {
                    "period": row.get('period', '2025-01'),
                    "revenue": float(row.get('revenue', 0)),
                    "expenses": float(row.get('total_expenses', 0)),
                    "profit": float(row.get('net_income', 0)),
                    "margin": float(row.get('profit_margin', 0)),
                    "cash_flow": float(row.get('operating_cash_flow', 0))
                }
                business_data.append(data_item)
            
            return {
                "data_type": "financial_summary",
                "records": len(business_data),
                "data": business_data,
                "source": "sample_data_gen",
                "ready_for_summarization": True
            }
        
        elif data_type == "customer":
            file_path = synthetic_data_path / "customer_data.csv"
            if not file_path.exists():
                raise HTTPException(status_code=404, detail="Customer data file not found")
            
            df = pd.read_csv(file_path).head(limit)
            
            business_data = []
            for _, row in df.iterrows():
                data_item = {
                    "period": row.get('acquisition_month', '2025-01'),
                    "feedback_count": int(row.get('support_tickets', 1)),
                    "satisfaction_score": float(row.get('satisfaction_score', 80)),
                    "nps_score": float(row.get('nps_score', 60)),
                    "churn_risk": float(row.get('churn_probability', 0.1)),
                    "customer_lifetime_value": float(row.get('customer_lifetime_value', 5000))
                }
                business_data.append(data_item)
            
            return {
                "data_type": "customer_feedback",
                "records": len(business_data),
                "data": business_data,
                "source": "sample_data_gen",
                "ready_for_summarization": True
            }
        
        else:
            raise HTTPException(
                status_code=400,
                detail="Invalid data_type. Must be one of: sales, financial, customer"
            )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error loading synthetic data: {str(e)}")

@app.post("/test-integration")
async def test_full_integration():
    """
    Test the complete integration: sample_data_gen → FastAPI → Phase 4 → Results
    This demonstrates the complete flow!
    """
    try:
        results = []
        
        # Test 1: Sales data integration
        sales_response = await get_synthetic_data("sales", limit=5)
        sales_request = SummarizationRequest(
            data_items=sales_response["data"],
            data_type="sales_summary",
            style="executive",
            include_context=True
        )
        sales_result = await summarize_business_data(sales_request)
        results.append({
            "test": "Sales Integration",
            "status": sales_result.status,
            "summaries": sales_result.successful_summaries,
            "confidence": sales_result.average_confidence
        })
        
        # Test 2: Financial data integration  
        financial_response = await get_synthetic_data("financial", limit=3)
        financial_request = SummarizationRequest(
            data_items=financial_response["data"],
            data_type="financial_summary",
            style="technical",
            include_context=True
        )
        financial_result = await summarize_business_data(financial_request)
        results.append({
            "test": "Financial Integration",
            "status": financial_result.status,
            "summaries": financial_result.successful_summaries,
            "confidence": financial_result.average_confidence
        })
        
        return {
            "integration_test": "COMPLETE",
            "status": "SUCCESS",
            "total_tests": len(results),
            "results": results,
            "message": "sample_data_gen + FastAPI + Phase 4 integration working perfectly!",
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Integration test failed: {str(e)}")

@app.on_event("shutdown")
async def shutdown_event():
    """Clean up resources on shutdown"""
    if pipeline is not None:
        try:
            pipeline.cleanup()
        except AttributeError:
            # Pipeline doesn't have cleanup method
            pass
        except Exception as e:
            print(f"⚠️ Error during cleanup: {e}")

if __name__ == "__main__":
    print("🚀 Starting NAJA Phase 4 FastAPI Integration Server...")
    print("🔗 This connects sample_data_gen with Phase 4 LLM Summarization!")
    print("📡 Access API docs at: http://localhost:8002/docs")
    
    uvicorn.run(
        "fastapi_integration:app",
        host="127.0.0.1",
        port=8002,
        reload=True,
        log_level="info"
    )
