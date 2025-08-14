"""
PHASE 6.3 - /evaluate endpoint (score query)
Endpoint for evaluation and scoring of executive summaries
"""

import logging
from typing import Dict, List, Optional, Any
from fastapi import APIRouter, HTTPException, Depends, Query, Body
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from datetime import datetime

from .business_criteria import business_evaluator, ComprehensiveEvaluation
from .model_comparison import model_analyzer, ComparisonResult
from .evaluation_persistence import evaluation_store

logger = logging.getLogger(__name__)

# Router for evaluation endpoints
evaluation_router = APIRouter(prefix="/evaluate", tags=["evaluation"])

# Pydantic models for requests/responses
class EvaluationRequest(BaseModel):
    """Request for summary evaluation"""
    summary_text: str = Field(..., description="Executive summary text to evaluate")
    summary_id: Optional[str] = Field(None, description="Optional summary ID")
    model_name: Optional[str] = Field(None, description="Name of the model that generated the summary")
    save_result: bool = Field(True, description="Whether to save the result")

class ComparisonRequest(BaseModel):
    """Request for model comparison"""
    model_names: List[str] = Field(..., description="List of model names to compare")
    days_back: int = Field(30, description="Days of history to consider")

class EvaluationResponse(BaseModel):
    """Evaluation response"""
    evaluation_id: str
    summary_id: str
    timestamp: str
    overall_score: float
    percentage: float
    grade: str
    business_readiness: bool
    individual_results: List[Dict[str, Any]]
    strengths: List[str]
    weaknesses: List[str]
    recommendations: List[str]

class ComparisonResponse(BaseModel):
    """Model comparison response"""
    comparison_id: str
    timestamp: str
    models_compared: List[str]
    winner: str
    winner_score: float
    recommendations: List[str]
    rankings: Dict[str, List[str]]
    detailed_metrics: Dict[str, Any]

@evaluation_router.post("/summary", response_model=EvaluationResponse)
async def evaluate_summary(request: EvaluationRequest):
    """
    Evaluate an executive summary using business criteria
    
    This endpoint applies multiple evaluation criteria to determine
    the quality and readiness of a summary for executive presentation.
    """
    try:
        logger.info(f"🔍 Evaluating summary: {request.summary_id or 'unnamed'}")
        
        # Execute evaluation
        evaluation = business_evaluator.evaluate_summary(
            request.summary_text, 
            request.summary_id
        )
        
        # Save result if requested
        if request.save_result:
            evaluation_store.save_evaluation(evaluation, request.model_name)
            
            # Add to model history if specified
            if request.model_name:
                model_analyzer.add_evaluation(request.model_name, evaluation)
        
        # Convert to response
        response = EvaluationResponse(
            evaluation_id=f"eval_{evaluation.timestamp.strftime('%Y%m%d_%H%M%S')}",
            summary_id=evaluation.summary_id,
            timestamp=evaluation.timestamp.isoformat(),
            overall_score=evaluation.overall_score,
            percentage=evaluation.percentage,
            grade=evaluation.grade,
            business_readiness=evaluation.business_readiness,
            individual_results=[
                {
                    "criterion": result.criterion_name,
                    "score": result.score,
                    "percentage": result.percentage,
                    "details": result.details,
                    "suggestions": result.suggestions
                }
                for result in evaluation.individual_results
            ],
            strengths=evaluation.strengths,
            weaknesses=evaluation.weaknesses,
            recommendations=evaluation.recommendations
        )
        
        logger.info(f"✅ Evaluation complete: {evaluation.percentage:.1f}% ({evaluation.grade})")
        return response
        
    except Exception as e:
        logger.error(f"❌ Evaluation failed: {e}")
        raise HTTPException(status_code=500, detail=f"Evaluation failed: {str(e)}")

@evaluation_router.post("/models/compare", response_model=ComparisonResponse)
async def compare_models(request: ComparisonRequest):
    """
    Compare performance of multiple LLM models
    
    This endpoint analyzes the evaluation history of different models
    and provides a detailed comparison of their performances.
    """
    try:
        logger.info(f"🔍 Comparing models: {request.model_names}")
        
        if len(request.model_names) < 2:
            raise HTTPException(
                status_code=400, 
                detail="Need at least 2 models for comparison"
            )
        
        # Execute comparison
        comparison = model_analyzer.compare_models(
            request.model_names, 
            request.days_back
        )
        
        # Save result
        evaluation_store.save_comparison(comparison)
        
        # Convert to response
        response = ComparisonResponse(
            comparison_id=comparison.comparison_id,
            timestamp=comparison.timestamp.isoformat(),
            models_compared=comparison.models_compared,
            winner=comparison.winner,
            winner_score=comparison.winner_score,
            recommendations=comparison.recommendations,
            rankings={
                "quality": comparison.quality_ranking,
                "speed": comparison.speed_ranking,
                "cost_efficiency": comparison.cost_efficiency_ranking
            },
            detailed_metrics={
                model_name: {
                    "avg_score": metrics.avg_score,
                    "avg_generation_time": metrics.avg_generation_time,
                    "avg_cost": metrics.avg_cost,
                    "total_evaluations": metrics.total_evaluations,
                    "success_rate": metrics.success_rate,
                    "business_readiness_rate": metrics.business_readiness_rate,
                    "strengths": metrics.strengths,
                    "weaknesses": metrics.weaknesses,
                    "typical_use_cases": metrics.typical_use_cases
                }
                for model_name, metrics in comparison.detailed_metrics.items()
            }
        )
        
        logger.info(f"✅ Model comparison complete. Winner: {comparison.winner}")
        return response
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"❌ Model comparison failed: {e}")
        raise HTTPException(status_code=500, detail=f"Comparison failed: {str(e)}")

@evaluation_router.get("/summary/{evaluation_id}")
async def get_evaluation(evaluation_id: str):
    """Retrieve a specific evaluation by ID"""
    try:
        evaluation = evaluation_store.get_evaluation(evaluation_id)
        if not evaluation:
            raise HTTPException(status_code=404, detail="Evaluation not found")
        
        return evaluation
        
    except Exception as e:
        logger.error(f"❌ Failed to get evaluation {evaluation_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@evaluation_router.get("/models/{model_name}/metrics")
async def get_model_metrics(
    model_name: str,
    days_back: int = Query(30, description="Days of history to consider")
):
    """Get performance metrics for a specific model"""
    try:
        metrics = model_analyzer.calculate_model_metrics(model_name, days_back)
        
        if not metrics:
            raise HTTPException(
                status_code=404, 
                detail=f"No data found for model {model_name}"
            )
        
        return {
            "model_name": metrics.model_name,
            "avg_score": metrics.avg_score,
            "avg_generation_time": metrics.avg_generation_time,
            "avg_cost": metrics.avg_cost,
            "total_evaluations": metrics.total_evaluations,
            "success_rate": metrics.success_rate,
            "business_readiness_rate": metrics.business_readiness_rate,
            "strengths": metrics.strengths,
            "weaknesses": metrics.weaknesses,
            "typical_use_cases": metrics.typical_use_cases
        }
        
    except Exception as e:
        logger.error(f"❌ Failed to get metrics for {model_name}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@evaluation_router.get("/models/summary")
async def get_models_summary(
    days_back: int = Query(30, description="Days of history to consider")
):
    """Get summary of all models"""
    try:
        summary = model_analyzer.get_model_summary(days_back)
        return summary
        
    except Exception as e:
        logger.error(f"❌ Failed to get models summary: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@evaluation_router.get("/comparisons/history")
async def get_comparison_history(
    limit: int = Query(10, description="Number of comparisons to return")
):
    """Get history of model comparisons"""
    try:
        history = model_analyzer.get_comparison_history(limit)
        
        return [
            {
                "comparison_id": comp.comparison_id,
                "timestamp": comp.timestamp.isoformat(),
                "models_compared": comp.models_compared,
                "winner": comp.winner,
                "winner_score": comp.winner_score
            }
            for comp in history
        ]
        
    except Exception as e:
        logger.error(f"❌ Failed to get comparison history: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@evaluation_router.get("/criteria/info")
async def get_evaluation_criteria():
    """Get information about configured evaluation criteria"""
    try:
        criteria_info = business_evaluator.get_criteria_summary()
        
        # Add criteria details
        criteria_details = []
        for criterion in business_evaluator.criteria:
            criteria_details.append({
                "name": criterion.name,
                "description": criterion.description,
                "metric_type": criterion.metric_type.value,
                "severity": criterion.severity.value,
                "weight": criterion.weight,
                "max_score": criterion.max_score
            })
        
        criteria_info["criteria_details"] = criteria_details
        return criteria_info
        
    except Exception as e:
        logger.error(f"❌ Failed to get criteria info: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@evaluation_router.post("/batch")
async def batch_evaluate_summaries(
    summaries: List[EvaluationRequest] = Body(...)
):
    """Avalia múltiplos sumários em lote"""
    try:
        if len(summaries) > 50:  # Limite de segurança
            raise HTTPException(
                status_code=400, 
                detail="Batch size too large. Maximum 50 summaries."
            )
        
        results = []
        for summary_request in summaries:
            try:
                # Avalia sumário individual
                evaluation = business_evaluator.evaluate_summary(
                    summary_request.summary_text,
                    summary_request.summary_id
                )
                
                # Salva se solicitado
                if summary_request.save_result:
                    evaluation_store.save_evaluation(evaluation, summary_request.model_name)
                
                results.append({
                    "summary_id": evaluation.summary_id,
                    "overall_score": evaluation.overall_score,
                    "percentage": evaluation.percentage,
                    "grade": evaluation.grade,
                    "business_readiness": evaluation.business_readiness,
                    "status": "success"
                })
                
            except Exception as e:
                logger.warning(f"⚠️ Failed to evaluate summary {summary_request.summary_id}: {e}")
                results.append({
                    "summary_id": summary_request.summary_id or "unknown",
                    "status": "error",
                    "error": str(e)
                })
        
        # Estatísticas do lote
        successful = len([r for r in results if r["status"] == "success"])
        avg_score = statistics.mean([
            r["overall_score"] for r in results 
            if r["status"] == "success"
        ]) if successful > 0 else 0
        
        return {
            "batch_results": results,
            "summary": {
                "total_summaries": len(summaries),
                "successful": successful,
                "failed": len(summaries) - successful,
                "average_score": avg_score
            }
        }
        
    except Exception as e:
        logger.error(f"❌ Batch evaluation failed: {e}")
        raise HTTPException(status_code=500, detail=f"Batch evaluation failed: {str(e)}")

# Specific health check for evaluation
@evaluation_router.get("/health")
async def evaluation_health():
    """Health check for evaluation system"""
    try:
        # Test evaluation criteria
        criteria_count = len(business_evaluator.criteria)
        
        # Testa armazenamento
        storage_ok = evaluation_store.health_check()
        
        # Count evaluations and comparisons
        total_evaluations = evaluation_store.count_evaluations()
        total_comparisons = len(model_analyzer.comparison_cache)
        
        return {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "criteria_loaded": criteria_count,
            "storage_ok": storage_ok,
            "total_evaluations": total_evaluations,
            "total_comparisons": total_comparisons,
            "available_models": len(model_analyzer.evaluation_history)
        }
        
    except Exception as e:
        logger.error(f"❌ Evaluation health check failed: {e}")
        return JSONResponse(
            status_code=503,
            content={
                "status": "unhealthy",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
        )
