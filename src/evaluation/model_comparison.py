"""
PHASE 6.2 - Implementation of Model Comparative Analysis
Comparative analysis system between different LLM models
"""

import logging
import asyncio
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import statistics
import json

from .business_criteria import ComprehensiveEvaluation, business_evaluator

logger = logging.getLogger(__name__)

@dataclass
class ModelPerformanceMetrics:
    """Performance metrics for a model"""
    model_name: str
    avg_score: float
    avg_generation_time: float
    avg_cost: float
    total_evaluations: int
    success_rate: float
    business_readiness_rate: float
    strengths: List[str]
    weaknesses: List[str]
    typical_use_cases: List[str]

@dataclass
class ComparisonResult:
    """Model comparison result"""
    comparison_id: str
    timestamp: datetime
    models_compared: List[str]
    winner: str
    winner_score: float
    detailed_metrics: Dict[str, ModelPerformanceMetrics]
    recommendations: List[str]
    best_for_use_cases: Dict[str, str]  # use_case -> best_model
    cost_efficiency_ranking: List[str]
    speed_ranking: List[str]
    quality_ranking: List[str]

@dataclass
class ModelEvaluationHistory:
    """Model evaluation history"""
    model_name: str
    evaluations: List[ComprehensiveEvaluation]
    created_at: datetime
    last_updated: datetime

class ModelComparativeAnalyzer:
    """LLM model comparative analyzer"""
    
    def __init__(self):
        self.evaluation_history: Dict[str, ModelEvaluationHistory] = {}
        self.comparison_cache: Dict[str, ComparisonResult] = {}
        logger.info("✅ Model Comparative Analyzer initialized")
    
    def add_evaluation(self, model_name: str, evaluation: ComprehensiveEvaluation):
        """Add an evaluation to a model's history"""
        if model_name not in self.evaluation_history:
            self.evaluation_history[model_name] = ModelEvaluationHistory(
                model_name=model_name,
                evaluations=[],
                created_at=datetime.now(),
                last_updated=datetime.now()
            )
        
        self.evaluation_history[model_name].evaluations.append(evaluation)
        self.evaluation_history[model_name].last_updated = datetime.now()
        
        # Limit history to last 100 evaluations per model
        if len(self.evaluation_history[model_name].evaluations) > 100:
            self.evaluation_history[model_name].evaluations = \
                self.evaluation_history[model_name].evaluations[-100:]
        
        logger.info(f"📊 Added evaluation for {model_name}. Total: {len(self.evaluation_history[model_name].evaluations)}")
    
    def calculate_model_metrics(self, model_name: str, days_back: int = 30) -> Optional[ModelPerformanceMetrics]:
        """Calculate performance metrics for a model"""
        if model_name not in self.evaluation_history:
            return None
        
        # Filter recent evaluations
        cutoff_date = datetime.now() - timedelta(days=days_back)
        recent_evaluations = [
            eval for eval in self.evaluation_history[model_name].evaluations
            if eval.timestamp >= cutoff_date
        ]
        
        if not recent_evaluations:
            return None
        
        # Calculate basic metrics
        scores = [eval.overall_score for eval in recent_evaluations]
        avg_score = statistics.mean(scores)
        
        # Simulate time and cost metrics (in production, would come from real LLMs)
        avg_generation_time = self._simulate_generation_time(model_name)
        avg_cost = self._simulate_cost(model_name)
        
        # Success rate (evaluations without error)
        success_rate = len([e for e in recent_evaluations if not hasattr(e, 'error')]) / len(recent_evaluations) * 100
        
        # Business readiness rate
        business_ready = len([e for e in recent_evaluations if e.business_readiness])
        business_readiness_rate = business_ready / len(recent_evaluations) * 100
        
        # Analisa forças e fraquezas
        strengths, weaknesses = self._analyze_model_patterns(recent_evaluations)
        
        # Determina casos de uso típicos
        typical_use_cases = self._determine_use_cases(model_name, avg_score, avg_generation_time, avg_cost)
        
        return ModelPerformanceMetrics(
            model_name=model_name,
            avg_score=avg_score,
            avg_generation_time=avg_generation_time,
            avg_cost=avg_cost,
            total_evaluations=len(recent_evaluations),
            success_rate=success_rate,
            business_readiness_rate=business_readiness_rate,
            strengths=strengths,
            weaknesses=weaknesses,
            typical_use_cases=typical_use_cases
        )
    
    def compare_models(self, model_names: List[str], days_back: int = 30) -> ComparisonResult:
        """Compare multiple models based on performance metrics"""
        comparison_id = f"comp_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        logger.info(f"🔍 Comparing {len(model_names)} models: {model_names}")
        
        # Calculate metrics for each model
        detailed_metrics = {}
        valid_models = []
        
        for model_name in model_names:
            metrics = self.calculate_model_metrics(model_name, days_back)
            if metrics:
                detailed_metrics[model_name] = metrics
                valid_models.append(model_name)
            else:
                logger.warning(f"⚠️ No data available for model {model_name}")
        
        if len(valid_models) < 2:
            raise ValueError("Need at least 2 models with data for comparison")
        
        # Determine overall winner (based on weighted score)
        winner = max(valid_models, key=lambda m: self._calculate_composite_score(detailed_metrics[m]))
        winner_score = detailed_metrics[winner].avg_score
        
        # Create rankings
        quality_ranking = sorted(valid_models, key=lambda m: detailed_metrics[m].avg_score, reverse=True)
        speed_ranking = sorted(valid_models, key=lambda m: detailed_metrics[m].avg_generation_time)
        cost_efficiency_ranking = sorted(valid_models, key=lambda m: detailed_metrics[m].avg_cost)
        
        # Determine best model for each use case
        best_for_use_cases = self._determine_best_for_use_cases(detailed_metrics)
        
        # Generate recommendations
        recommendations = self._generate_comparison_recommendations(detailed_metrics, quality_ranking)
        
        result = ComparisonResult(
            comparison_id=comparison_id,
            timestamp=datetime.now(),
            models_compared=valid_models,
            winner=winner,
            winner_score=winner_score,
            detailed_metrics=detailed_metrics,
            recommendations=recommendations,
            best_for_use_cases=best_for_use_cases,
            cost_efficiency_ranking=cost_efficiency_ranking,
            speed_ranking=speed_ranking,
            quality_ranking=quality_ranking
        )
        
        # Cache the result
        self.comparison_cache[comparison_id] = result
        
        logger.info(f"✅ Model comparison complete. Winner: {winner} ({winner_score:.2f})")
        return result
    
    def _calculate_composite_score(self, metrics: ModelPerformanceMetrics) -> float:
        """Calculate composite score considering quality, speed and cost"""
        # Normalize metrics (0-1)
        quality_score = metrics.avg_score / 10.0  # Assume max 10
        speed_score = max(0, 1 - (metrics.avg_generation_time / 30.0))  # Penalize > 30s
        cost_score = max(0, 1 - (metrics.avg_cost / 1.0))  # Penalize > $1
        business_score = metrics.business_readiness_rate / 100.0
        
        # Weights: quality (40%), business readiness (30%), speed (20%), cost (10%)
        composite = (quality_score * 0.4 + 
                    business_score * 0.3 + 
                    speed_score * 0.2 + 
                    cost_score * 0.1)
        
        return composite
    
    def _analyze_model_patterns(self, evaluations: List[ComprehensiveEvaluation]) -> Tuple[List[str], List[str]]:
        """Analyze patterns of strengths and weaknesses of a model"""
        # Conta frequência de forças e fraquezas
        strength_counter = {}
        weakness_counter = {}
        
        for eval in evaluations:
            for strength in eval.strengths:
                strength_counter[strength] = strength_counter.get(strength, 0) + 1
            for weakness in eval.weaknesses:
                weakness_counter[weakness] = weakness_counter.get(weakness, 0) + 1
        
        # Pega as mais frequentes
        common_strengths = sorted(strength_counter.items(), key=lambda x: x[1], reverse=True)[:3]
        common_weaknesses = sorted(weakness_counter.items(), key=lambda x: x[1], reverse=True)[:3]
        
        strengths = [s[0] for s in common_strengths]
        weaknesses = [w[0] for w in common_weaknesses]
        
        return strengths, weaknesses
    
    def _determine_use_cases(self, model_name: str, avg_score: float, 
                           avg_time: float, avg_cost: float) -> List[str]:
        """Determine ideal use cases for a model"""
        use_cases = []
        
        if avg_score >= 8.0:
            use_cases.append("High-quality executive reports")
        if avg_time <= 5.0:
            use_cases.append("Real-time analysis")
        if avg_cost <= 0.1:
            use_cases.append("High-volume processing")
        if avg_score >= 7.0 and avg_time <= 10.0:
            use_cases.append("Interactive dashboards")
        if avg_score >= 6.5:
            use_cases.append("Automated reporting")
        
        return use_cases if use_cases else ["General purpose summarization"]
    
    def _determine_best_for_use_cases(self, metrics: Dict[str, ModelPerformanceMetrics]) -> Dict[str, str]:
        """Determine the best model for each use case"""
        use_cases = {
            "highest_quality": max(metrics.keys(), key=lambda m: metrics[m].avg_score),
            "fastest_generation": min(metrics.keys(), key=lambda m: metrics[m].avg_generation_time),
            "most_cost_effective": min(metrics.keys(), key=lambda m: metrics[m].avg_cost),
            "best_business_readiness": max(metrics.keys(), key=lambda m: metrics[m].business_readiness_rate),
            "most_reliable": max(metrics.keys(), key=lambda m: metrics[m].success_rate)
        }
        
        return use_cases
    
    def _generate_comparison_recommendations(self, metrics: Dict[str, ModelPerformanceMetrics], 
                                           quality_ranking: List[str]) -> List[str]:
        """Generate recommendations based on comparison"""
        recommendations = []
        
        best_model = quality_ranking[0]
        worst_model = quality_ranking[-1]
        
        recommendations.append(f"Use {best_model} for critical executive communications")
        
        if len(quality_ranking) > 1:
            second_best = quality_ranking[1]
            recommendations.append(f"Consider {second_best} as backup option")
        
        # Specific recommendations
        fastest = min(metrics.keys(), key=lambda m: metrics[m].avg_generation_time)
        cheapest = min(metrics.keys(), key=lambda m: metrics[m].avg_cost)
        
        if fastest != best_model:
            recommendations.append(f"Use {fastest} for time-critical analysis")
        
        if cheapest != best_model and metrics[cheapest].avg_score >= 6.0:
            recommendations.append(f"Use {cheapest} for high-volume, cost-sensitive tasks")
        
        # Warning about problematic models
        for model_name, model_metrics in metrics.items():
            if model_metrics.business_readiness_rate < 50:
                recommendations.append(f"⚠️ {model_name} needs improvement in business readiness")
        
        return recommendations
    
    def _simulate_generation_time(self, model_name: str) -> float:
        """Simulate generation time (replace with real data in production)"""
        # Simulation based on model name
        if "gpt-4" in model_name.lower():
            return 8.5
        elif "gpt-3.5" in model_name.lower():
            return 3.2
        elif "claude" in model_name.lower():
            return 6.1
        elif "llama" in model_name.lower():
            return 12.3
        else:
            return 7.0
    
    def _simulate_cost(self, model_name: str) -> float:
        """Simulate generation cost (replace with real data in production)"""
        # Simulation based on model name
        if "gpt-4" in model_name.lower():
            return 0.25
        elif "gpt-3.5" in model_name.lower():
            return 0.05
        elif "claude" in model_name.lower():
            return 0.18
        elif "llama" in model_name.lower():
            return 0.02
        else:
            return 0.10
    
    def get_model_summary(self, days_back: int = 30) -> Dict[str, Any]:
        """Return summary of all models"""
        summary = {
            "total_models": len(self.evaluation_history),
            "models": {},
            "generated_at": datetime.now().isoformat()
        }
        
        for model_name in self.evaluation_history.keys():
            metrics = self.calculate_model_metrics(model_name, days_back)
            if metrics:
                summary["models"][model_name] = {
                    "avg_score": metrics.avg_score,
                    "total_evaluations": metrics.total_evaluations,
                    "business_readiness_rate": metrics.business_readiness_rate,
                    "typical_use_cases": metrics.typical_use_cases
                }
        
        return summary
    
    def get_comparison_history(self, limit: int = 10) -> List[ComparisonResult]:
        """Return comparison history"""
        sorted_comparisons = sorted(
            self.comparison_cache.values(),
            key=lambda c: c.timestamp,
            reverse=True
        )
        return sorted_comparisons[:limit]

# Instância global
model_analyzer = ModelComparativeAnalyzer()

def compare_llm_models(model_names: List[str], days_back: int = 30) -> ComparisonResult:
    """Utility function for quick model comparison"""
    return model_analyzer.compare_models(model_names, days_back)
