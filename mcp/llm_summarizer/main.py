"""
LLM Summarizer Service - MCP System
Handles AI-powered summarization of business data and documents
"""
import logging
import asyncio
import json
import re
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union
from contextlib import asynccontextmanager
import httpx
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware

# Import MCP contracts
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from contracts.data_types import BusinessDataType
from contracts.service_interfaces import (
    ServiceRegistration, ServiceStatus, ProcessingStatus, ServiceType,
    BaseRequest, BaseResponse
)
from contracts.settings import LLMSummarizerSettings

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Define specific request/response models for LLM Summarizer
class SummarizationRequest(BaseRequest):
    """Request for content summarization"""
    content: Dict[str, Any]
    data_type: BusinessDataType
    summary_type: str = "executive"  # executive, technical, brief
    max_length: Optional[int] = 200
    focus_areas: Optional[List[str]] = None

class SummarizationResponse(BaseResponse):
    """Response from summarization"""
    summary: Optional[str] = None
    key_points: Optional[List[str]] = None
    summary_type: str = "executive"
    word_count: Optional[int] = None
    confidence_score: Optional[float] = None

class BusinessSummarizer:
    """AI-powered business content summarizer"""
    
    def __init__(self):
        self.summary_templates = {
            BusinessDataType.SALES_SUMMARY: {
                "executive": "Sales Performance Overview: {period} achieved ${total_sales:,.2f} in total sales. {analysis}",
                "technical": "Period: {period} | Total Sales: ${total_sales:,.2f} | Transactions: {transaction_count} | {details}",
                "brief": "{period}: ${total_sales:,.2f} sales {trend}"
            },
            BusinessDataType.FINANCIAL_SUMMARY: {
                "executive": "Financial Performance: {period} recorded ${revenue:,.2f} revenue, ${expenses:,.2f} expenses, yielding ${profit:,.2f} profit. {analysis}",
                "technical": "Revenue: ${revenue:,.2f} | Expenses: ${expenses:,.2f} | Profit: ${profit:,.2f} | Margin: {margin:.1f}%",
                "brief": "{period}: ${profit:,.2f} profit ({margin:+.1f}%)"
            },
            BusinessDataType.CUSTOMER_FEEDBACK: {
                "executive": "Customer Satisfaction: Average rating of {avg_rating:.1f}/5.0 based on feedback analysis. {sentiment_summary}",
                "technical": "Rating: {avg_rating:.1f}/5.0 | Sentiment: {sentiment} | Themes: {themes}",
                "brief": "{avg_rating:.1f}/5.0 rating - {sentiment} feedback"
            },
            BusinessDataType.QUARTERLY_REVIEW: {
                "executive": "Quarterly Review {period}: {performance_summary} Key achievements include {highlights}.",
                "technical": "Q{quarter} {year}: Performance metrics and operational analysis. {detailed_metrics}",
                "brief": "Q{quarter} {year}: {overall_performance}"
            }
        }
        
        self.processing_history: Dict[str, Any] = {}
    
    def _extract_key_metrics(self, content: Dict[str, Any], data_type: BusinessDataType) -> Dict[str, Any]:
        """Extract key metrics from content based on data type"""
        metrics = {}
        
        if data_type == BusinessDataType.SALES_SUMMARY:
            metrics.update({
                "total_sales": content.get("total_sales", 0),
                "period": content.get("period", "Unknown"),
                "transaction_count": len(content.get("transactions", [])),
                "growth_rate": content.get("growth_rate", 0)
            })
            
        elif data_type == BusinessDataType.FINANCIAL_SUMMARY:
            revenue = content.get("revenue", 0)
            expenses = content.get("expenses", 0)
            profit = revenue - expenses
            margin = (profit / revenue * 100) if revenue > 0 else 0
            
            metrics.update({
                "revenue": revenue,
                "expenses": expenses,
                "profit": profit,
                "margin": margin,
                "period": content.get("period", "Unknown")
            })
            
        elif data_type == BusinessDataType.CUSTOMER_FEEDBACK:
            ratings = []
            if "rating" in content:
                ratings = [content["rating"]]
            elif "ratings" in content:
                ratings = content["ratings"]
            
            avg_rating = sum(ratings) / len(ratings) if ratings else 0
            sentiment = "positive" if avg_rating >= 4 else "neutral" if avg_rating >= 3 else "negative"
            
            metrics.update({
                "avg_rating": avg_rating,
                "sentiment": sentiment,
                "feedback_count": len(ratings) if len(ratings) > 1 else 1,
                "themes": self._extract_themes(content.get("feedback_text", ""))
            })
            
        elif data_type == BusinessDataType.QUARTERLY_REVIEW:
            metrics.update({
                "quarter": content.get("quarter", "Q1"),
                "year": content.get("year", datetime.now().year),
                "period": content.get("period", "Q1"),
                "performance_score": content.get("performance_score", 75)
            })
        
        return metrics
    
    def _extract_themes(self, text: str) -> str:
        """Extract themes from feedback text"""
        if not text:
            return "general feedback"
        
        # Simple keyword-based theme extraction
        themes = []
        if any(word in text.lower() for word in ["quality", "product", "item"]):
            themes.append("product quality")
        if any(word in text.lower() for word in ["service", "support", "help"]):
            themes.append("customer service")
        if any(word in text.lower() for word in ["delivery", "shipping", "fast"]):
            themes.append("delivery")
        if any(word in text.lower() for word in ["price", "cost", "value"]):
            themes.append("pricing")
        
        return ", ".join(themes) if themes else "general experience"
    
    def _generate_analysis(self, content: Dict[str, Any], metrics: Dict[str, Any], data_type: BusinessDataType) -> str:
        """Generate intelligent analysis based on metrics"""
        analysis_parts = []
        
        if data_type == BusinessDataType.SALES_SUMMARY:
            sales = metrics.get("total_sales", 0)
            growth = metrics.get("growth_rate", 0)
            
            if sales > 100000:
                analysis_parts.append("Strong performance")
            elif sales > 50000:
                analysis_parts.append("Solid results")
            else:
                analysis_parts.append("Moderate performance")
                
            if growth > 10:
                analysis_parts.append(f"with {growth:.1f}% growth")
            elif growth > 0:
                analysis_parts.append(f"with modest {growth:.1f}% growth")
            else:
                analysis_parts.append("with declining trend")
                
        elif data_type == BusinessDataType.FINANCIAL_SUMMARY:
            margin = metrics.get("margin", 0)
            profit = metrics.get("profit", 0)
            
            if margin > 20:
                analysis_parts.append("Excellent profitability")
            elif margin > 10:
                analysis_parts.append("Good profit margins")
            elif margin > 0:
                analysis_parts.append("Positive but tight margins")
            else:
                analysis_parts.append("Operating at a loss")
                
            if profit > 50000:
                analysis_parts.append("indicating strong financial health")
            
        elif data_type == BusinessDataType.CUSTOMER_FEEDBACK:
            rating = metrics.get("avg_rating", 0)
            sentiment = metrics.get("sentiment", "neutral")
            
            if rating >= 4.5:
                analysis_parts.append("Exceptional customer satisfaction")
            elif rating >= 4.0:
                analysis_parts.append("High customer satisfaction")
            elif rating >= 3.0:
                analysis_parts.append("Moderate customer satisfaction")
            else:
                analysis_parts.append("Low customer satisfaction requiring attention")
                
            analysis_parts.append(f"with predominantly {sentiment} sentiment")
        
        return ". ".join(analysis_parts) + "." if analysis_parts else "Standard performance indicators."
    
    def _generate_key_points(self, content: Dict[str, Any], metrics: Dict[str, Any], data_type: BusinessDataType) -> List[str]:
        """Generate key points from content and metrics"""
        points = []
        
        if data_type == BusinessDataType.SALES_SUMMARY:
            points.append(f"Total sales: ${metrics.get('total_sales', 0):,.2f}")
            if metrics.get("transaction_count", 0) > 0:
                points.append(f"Transactions processed: {metrics['transaction_count']}")
            if metrics.get("growth_rate", 0) != 0:
                points.append(f"Growth rate: {metrics['growth_rate']:+.1f}%")
                
        elif data_type == BusinessDataType.FINANCIAL_SUMMARY:
            points.extend([
                f"Revenue: ${metrics.get('revenue', 0):,.2f}",
                f"Expenses: ${metrics.get('expenses', 0):,.2f}",
                f"Net profit: ${metrics.get('profit', 0):,.2f}",
                f"Profit margin: {metrics.get('margin', 0):.1f}%"
            ])
            
        elif data_type == BusinessDataType.CUSTOMER_FEEDBACK:
            points.extend([
                f"Average rating: {metrics.get('avg_rating', 0):.1f}/5.0",
                f"Overall sentiment: {metrics.get('sentiment', 'neutral')}",
                f"Main themes: {metrics.get('themes', 'general')}"
            ])
            
        # Add custom points from content
        if "highlights" in content:
            if isinstance(content["highlights"], list):
                points.extend(content["highlights"])
            else:
                points.append(str(content["highlights"]))
        
        return points[:5]  # Limit to 5 key points
    
    async def generate_summary(self, request: SummarizationRequest) -> SummarizationResponse:
        """Generate AI-powered summary"""
        request_id = request.request_id
        
        try:
            logger.info(f"Generating summary for request: {request_id}")
            
            # Store processing start
            self.processing_history[request_id] = {
                "start_time": datetime.now(),
                "data_type": request.data_type,
                "summary_type": request.summary_type,
                "status": ProcessingStatus.PROCESSING
            }
            
            # Extract metrics
            metrics = self._extract_key_metrics(request.content, request.data_type)
            
            # Generate analysis
            analysis = self._generate_analysis(request.content, metrics, request.data_type)
            
            # Get template
            templates = self.summary_templates.get(request.data_type, {})
            template = templates.get(request.summary_type, "Summary of {data_type}: {content}")
            
            # Create summary context
            summary_context = {**metrics, "analysis": analysis, "details": analysis}
            
            # Generate summary
            try:
                summary = template.format(**summary_context)
            except KeyError as e:
                # Fallback if template formatting fails
                summary = f"{request.data_type.value.replace('_', ' ').title()}: {analysis}"
            
            # Apply length constraints
            if request.max_length and len(summary) > request.max_length:
                summary = summary[:request.max_length-3] + "..."
            
            # Generate key points
            key_points = self._generate_key_points(request.content, metrics, request.data_type)
            
            # Calculate confidence score (simplified heuristic)
            confidence = 0.9 if len(key_points) >= 3 else 0.7 if len(key_points) >= 1 else 0.5
            
            # Calculate processing time
            processing_time = (datetime.now() - self.processing_history[request_id]["start_time"]).total_seconds()
            
            # Update history
            self.processing_history[request_id].update({
                "end_time": datetime.now(),
                "status": ProcessingStatus.COMPLETED,
                "summary_length": len(summary),
                "key_points_count": len(key_points)
            })
            
            logger.info(f"Successfully generated summary for request: {request_id}")
            
            return SummarizationResponse(
                request_id=request_id,
                status=ProcessingStatus.COMPLETED,
                summary=summary,
                key_points=key_points,
                summary_type=request.summary_type,
                word_count=len(summary.split()),
                confidence_score=confidence,
                processing_time_ms=int(processing_time * 1000)
            )
            
        except Exception as e:
            error_msg = str(e)
            logger.error(f"Error generating summary for request {request_id}: {error_msg}")
            
            # Update history with error
            if request_id in self.processing_history:
                processing_time = (datetime.now() - self.processing_history[request_id]["start_time"]).total_seconds()
                self.processing_history[request_id].update({
                    "end_time": datetime.now(),
                    "status": ProcessingStatus.FAILED,
                    "error": error_msg
                })
            
            return SummarizationResponse(
                request_id=request_id,
                status=ProcessingStatus.FAILED,
                message=error_msg,
                summary_type=request.summary_type,
                processing_time_ms=int(processing_time * 1000) if request_id in self.processing_history else 0
            )

# Global service instance
summarizer = BusinessSummarizer()
settings = LLMSummarizerSettings()

# Service registration with Service Registry
async def register_with_service_registry():
    """Register this service with the Service Registry"""
    registration = ServiceRegistration(
        service_id=f"llm-summarizer-{settings.service_port}",
        service_type=ServiceType.LLM_SUMMARIZATION,
        host=settings.service_host,
        port=settings.service_port,
        endpoints={
            "summarize": f"http://{settings.service_host}:{settings.service_port}/summarize",
            "health": f"http://{settings.service_host}:{settings.service_port}/health",
            "status": f"http://{settings.service_host}:{settings.service_port}/status"
        },
        metadata={
            "version": "1.0.0",
            "supported_data_types": [dt.value for dt in BusinessDataType],
            "summary_types": ["executive", "technical", "brief"],
            "max_content_size": 50000
        }
    )
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"http://{settings.registry_host}:{settings.registry_port}/register",
                json=registration.model_dump(),
                timeout=30.0
            )
            if response.status_code == 200:
                logger.info("Successfully registered with Service Registry")
            else:
                logger.warning(f"Failed to register with Service Registry: {response.status_code}")
    except Exception as e:
        logger.error(f"Error registering with Service Registry: {e}")

async def send_heartbeat():
    """Send periodic heartbeat to Service Registry"""
    while True:
        try:
            async with httpx.AsyncClient() as client:
                await client.post(
                    f"http://{settings.registry_host}:{settings.registry_port}/heartbeat",
                    json={"service_id": f"llm-summarizer-{settings.service_port}"},
                    timeout=10.0
                )
        except Exception as e:
            logger.warning(f"Heartbeat failed: {e}")
        
        await asyncio.sleep(30)  # Send heartbeat every 30 seconds

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan management"""
    # Startup
    logger.info("Starting LLM Summarizer Service...")
    await register_with_service_registry()
    
    # Start heartbeat task
    heartbeat_task = asyncio.create_task(send_heartbeat())
    
    yield
    
    # Shutdown
    logger.info("Shutting down LLM Summarizer Service...")
    heartbeat_task.cancel()
    try:
        await heartbeat_task
    except asyncio.CancelledError:
        pass

# FastAPI application
app = FastAPI(
    title="LLM Summarizer Service",
    description="MCP LLM Summarizer for AI-powered content summarization",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/summarize", response_model=SummarizationResponse)
async def summarize_content_endpoint(request: SummarizationRequest):
    """Generate AI-powered summary of content"""
    return await summarizer.generate_summary(request)

@app.get("/summary-types")
async def get_summary_types():
    """Get available summary types"""
    return {
        "summary_types": [
            {
                "type": "executive",
                "description": "High-level business overview suitable for executives"
            },
            {
                "type": "technical", 
                "description": "Detailed technical summary with metrics and specifics"
            },
            {
                "type": "brief",
                "description": "Concise one-line summary for quick reference"
            }
        ]
    }

@app.get("/templates/{data_type}")
async def get_templates(data_type: str):
    """Get summary templates for specific data type"""
    try:
        dt = BusinessDataType(data_type)
        templates = summarizer.summary_templates.get(dt, {})
        return {
            "data_type": data_type,
            "templates": templates
        }
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid data type: {data_type}")

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "llm-summarizer",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0"
    }

@app.get("/status")
async def get_status():
    """Get service status and statistics"""
    total_requests = len(summarizer.processing_history)
    completed = sum(1 for h in summarizer.processing_history.values() 
                   if h.get("status") == ProcessingStatus.COMPLETED)
    failed = sum(1 for h in summarizer.processing_history.values() 
                if h.get("status") == ProcessingStatus.FAILED)
    
    # Summary type distribution
    summary_types = {}
    for h in summarizer.processing_history.values():
        stype = h.get("summary_type", "unknown")
        summary_types[stype] = summary_types.get(stype, 0) + 1
    
    return {
        "service": "llm-summarizer",
        "status": ServiceStatus.HEALTHY,
        "statistics": {
            "total_requests": total_requests,
            "completed_requests": completed,
            "failed_requests": failed,
            "success_rate": completed / total_requests if total_requests > 0 else 0,
            "summary_type_distribution": summary_types,
            "supported_data_types": len([dt for dt in BusinessDataType])
        },
        "supported_data_types": [dt.value for dt in BusinessDataType],
        "summary_types": ["executive", "technical", "brief"],
        "uptime": datetime.now().isoformat(),
        "memory_usage": len(str(summarizer.processing_history))
    }

@app.get("/history/{request_id}")
async def get_request_history(request_id: str):
    """Get processing history for a specific request"""
    if request_id not in summarizer.processing_history:
        raise HTTPException(status_code=404, detail="Request ID not found")
    
    return summarizer.processing_history[request_id]

@app.get("/history")
async def get_all_request_history():
    """Get all request processing history"""
    return {
        "total_requests": len(summarizer.processing_history),
        "history": summarizer.processing_history
    }

if __name__ == "__main__":
    import uvicorn
    
    logger.info(f"Starting LLM Summarizer Service on {settings.service_host}:{settings.service_port}")
    uvicorn.run(
        app,
        host=settings.service_host,
        port=settings.service_port,
        log_level="info"
    )
