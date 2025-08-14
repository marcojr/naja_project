"""
FASE 6 - Automated Evaluation Module
Complete automatic evaluation system for executive summaries

Este módulo implementa:
- 6.1: Business criteria and evaluation metrics
- 6.2: Model comparative analysis 
- 6.3: /evaluate endpoint (score query)
- 6.5: Result persistence for reuse and analysis
"""

from .business_criteria import (
    BusinessCriteriaEvaluator,
    ComprehensiveEvaluation,
    EvaluationResult,
    MetricType,
    SeverityLevel,
    business_evaluator,
    evaluate_executive_summary
)

from .model_comparison import (
    ModelComparativeAnalyzer,
    ModelPerformanceMetrics,
    ComparisonResult,
    model_analyzer,
    compare_llm_models
)

from .evaluation_endpoints import evaluation_router

from .evaluation_persistence import (
    EvaluationPersistenceStore,
    evaluation_store
)

__all__ = [
    # Business Criteria
    'BusinessCriteriaEvaluator',
    'ComprehensiveEvaluation', 
    'EvaluationResult',
    'MetricType',
    'SeverityLevel',
    'business_evaluator',
    'evaluate_executive_summary',
    
    # Model Comparison
    'ModelComparativeAnalyzer',
    'ModelPerformanceMetrics',
    'ComparisonResult',
    'model_analyzer',
    'compare_llm_models',
    
    # API Endpoints
    'evaluation_router',
    
    # Persistence
    'EvaluationPersistenceStore',
    'evaluation_store'
]

__version__ = "6.0.0"
