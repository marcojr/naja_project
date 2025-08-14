"""
PHASE 6.1 - Business Criteria and Evaluation Metrics
Business criteria system for automatic evaluation of executive summaries
"""

import logging
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum
import re
import json
from datetime import datetime
import statistics

logger = logging.getLogger(__name__)

class MetricType(Enum):
    """Business evaluation metric types"""
    CLARITY = "clarity"
    COMPLETENESS = "completeness"
    ACCURACY = "accuracy"
    RELEVANCE = "relevance"
    ACTION_ORIENTATION = "action_orientation"
    EXECUTIVE_LEVEL = "executive_level"
    BUSINESS_CONTEXT = "business_context"

class SeverityLevel(Enum):
    """Severity levels for business criteria"""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"

@dataclass
class BusinessCriterion:
    """Individual business evaluation criterion"""
    name: str
    description: str
    metric_type: MetricType
    severity: SeverityLevel
    weight: float  # 0.0 to 1.0
    min_score: float = 0.0
    max_score: float = 10.0
    keywords: List[str] = field(default_factory=list)
    patterns: List[str] = field(default_factory=list)

@dataclass
class EvaluationResult:
    """Evaluation result for a single criterion"""
    criterion_name: str
    score: float
    max_possible: float
    percentage: float
    details: str
    suggestions: List[str] = field(default_factory=list)
    found_keywords: List[str] = field(default_factory=list)
    matched_patterns: List[str] = field(default_factory=list)

@dataclass
class ComprehensiveEvaluation:
    """Complete evaluation of an executive summary"""
    summary_id: str
    timestamp: datetime
    overall_score: float
    max_possible_score: float
    percentage: float
    grade: str
    individual_results: List[EvaluationResult]
    strengths: List[str]
    weaknesses: List[str]
    recommendations: List[str]
    business_readiness: bool

class BusinessCriteriaEvaluator:
    """Business criteria evaluator for executive summaries"""
    
    def __init__(self):
        self.criteria = self._initialize_business_criteria()
        logger.info(f"✅ Business Criteria Evaluator initialized with {len(self.criteria)} criteria")
    
    def _initialize_business_criteria(self) -> List[BusinessCriterion]:
        """Initialize default business criteria"""
        return [
            # CLARITY - Clear and objective language
            BusinessCriterion(
                name="Executive Language Clarity",
                description="Use of clear, direct language appropriate for executives",
                metric_type=MetricType.CLARITY,
                severity=SeverityLevel.CRITICAL,
                weight=0.2,
                keywords=["recommend", "suggest", "action", "decision", "strategy", "implement"],
                patterns=[
                    r"\b(I recommend|We suggest|Action required|Next steps)\b",
                    r"\b(Key findings|Main insights|Critical issues)\b"
                ]
            ),
            
            # COMPLETENESS - Complete data coverage
            BusinessCriterion(
                name="Data Completeness",
                description="Adequate coverage of all important data aspects",
                metric_type=MetricType.COMPLETENESS,
                severity=SeverityLevel.HIGH,
                weight=0.18,
                keywords=["revenue", "cost", "profit", "growth", "performance", "metrics", "KPI"],
                patterns=[
                    r"\$[\d,]+\.?\d*[KMB]?",  # Monetary values
                    r"\d+\.?\d*%",  # Percentages
                    r"\b\d+\.\d+\b"  # Numeric metrics
                ]
            ),
            
            # ACCURACY - Precise and verifiable information
            BusinessCriterion(
                name="Information Accuracy",
                description="Accuracy and consistency of presented information",
                metric_type=MetricType.ACCURACY,
                severity=SeverityLevel.CRITICAL,
                weight=0.15,
                keywords=["accurate", "verified", "confirmed", "validated", "measured"],
                patterns=[
                    r"\b(based on|according to|data shows|analysis reveals)\b",
                    r"\b(Q[1-4]|quarter|monthly|annual|YoY|MoM)\b"
                ]
            ),
            
            # RELEVANCE - Information relevant for decision making
            BusinessCriterion(
                name="Business Relevance",
                description="Relevance of information for executive decision making",
                metric_type=MetricType.RELEVANCE,
                severity=SeverityLevel.HIGH,
                weight=0.15,
                keywords=["impact", "risk", "opportunity", "challenge", "market", "competitive"],
                patterns=[
                    r"\b(high impact|significant|critical|important|urgent)\b",
                    r"\b(market share|competitive|advantage|threat)\b"
                ]
            ),
            
            # ACTION ORIENTATION - Focus on actions and decisions
            BusinessCriterion(
                name="Action Orientation",
                description="Focus on concrete actions and next steps",
                metric_type=MetricType.ACTION_ORIENTATION,
                severity=SeverityLevel.HIGH,
                weight=0.12,
                keywords=["action", "implement", "execute", "prioritize", "focus", "invest"],
                patterns=[
                    r"\b(should|must|need to|recommend|propose)\b",
                    r"\b(next steps|action items|priorities|immediate)\b"
                ]
            ),
            
            # EXECUTIVE LEVEL - Appropriate for executive audience
            BusinessCriterion(
                name="Executive Level Appropriateness",
                description="Content appropriate for executive audience (no excessive technical details)",
                metric_type=MetricType.EXECUTIVE_LEVEL,
                severity=SeverityLevel.MEDIUM,
                weight=0.1,
                keywords=["strategic", "overview", "summary", "key", "main", "primary"],
                patterns=[
                    r"\b(strategic|high-level|overview|summary)\b",
                    r"\b(board|executives|leadership|management)\b"
                ]
            ),
            
            # BUSINESS CONTEXT - Proper use of business terminology
            BusinessCriterion(
                name="Business Context Integration",
                description="Adequate integration with business context and terminology",
                metric_type=MetricType.BUSINESS_CONTEXT,
                severity=SeverityLevel.MEDIUM,
                weight=0.1,
                keywords=["ROI", "EBITDA", "CAC", "LTV", "churn", "pipeline", "conversion"],
                patterns=[
                    r"\b(ROI|EBITDA|CAC|LTV|ARR|MRR)\b",
                    r"\b(pipeline|funnel|conversion|retention|churn)\b"
                ]
            )
        ]
    
    def evaluate_summary(self, summary_text: str, summary_id: str = None) -> ComprehensiveEvaluation:
        """Evaluate an executive summary using business criteria"""
        if not summary_id:
            summary_id = f"eval_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        logger.info(f"🔍 Evaluating summary {summary_id} with {len(self.criteria)} criteria")
        
        # Evaluate each criterion individually
        individual_results = []
        total_weighted_score = 0.0
        total_weight = 0.0
        
        for criterion in self.criteria:
            result = self._evaluate_criterion(summary_text, criterion)
            individual_results.append(result)
            
            # Calculate weighted score
            weighted_score = (result.score / result.max_possible) * criterion.weight
            total_weighted_score += weighted_score
            total_weight += criterion.weight
        
        # Calculate overall score
        overall_percentage = (total_weighted_score / total_weight) * 100 if total_weight > 0 else 0
        overall_score = overall_percentage * 10 / 100  # Convert to 0-10 scale
        
        # Determine grade
        grade = self._calculate_grade(overall_percentage)
        
        # Generate insights
        strengths, weaknesses, recommendations = self._generate_insights(individual_results)
        
        # Determine business readiness
        business_readiness = self._assess_business_readiness(individual_results, overall_percentage)
        
        evaluation = ComprehensiveEvaluation(
            summary_id=summary_id,
            timestamp=datetime.now(),
            overall_score=overall_score,
            max_possible_score=10.0,
            percentage=overall_percentage,
            grade=grade,
            individual_results=individual_results,
            strengths=strengths,
            weaknesses=weaknesses,
            recommendations=recommendations,
            business_readiness=business_readiness
        )
        
        logger.info(f"✅ Evaluation complete: {overall_percentage:.1f}% ({grade}) - Business Ready: {business_readiness}")
        return evaluation
    
    def _evaluate_criterion(self, summary_text: str, criterion: BusinessCriterion) -> EvaluationResult:
        """Evaluate a specific criterion"""
        score = 0.0
        details = []
        found_keywords = []
        matched_patterns = []
        suggestions = []
        
        # Keyword analysis
        keyword_score = 0.0
        if criterion.keywords:
            for keyword in criterion.keywords:
                if keyword.lower() in summary_text.lower():
                    found_keywords.append(keyword)
                    keyword_score += 1
            
            keyword_score = min(keyword_score / len(criterion.keywords), 1.0) * 4  # Maximum 4 points
        
        # Pattern analysis
        pattern_score = 0.0
        if criterion.patterns:
            for pattern in criterion.patterns:
                matches = re.findall(pattern, summary_text, re.IGNORECASE)
                if matches:
                    matched_patterns.extend(matches)
                    pattern_score += len(matches) * 0.5
            
            pattern_score = min(pattern_score, 3.0)  # Maximum 3 points
        
        # Specific analysis by metric type
        specific_score = self._evaluate_specific_metric(summary_text, criterion.metric_type)
        
        # Total score (maximum 10)
        score = keyword_score + pattern_score + specific_score
        score = min(score, criterion.max_score)
        
        # Generate suggestions
        suggestions = self._generate_criterion_suggestions(criterion, found_keywords, matched_patterns, score)
        
        # Evaluation details
        details = f"Keywords: {len(found_keywords)}/{len(criterion.keywords)}, Patterns: {len(matched_patterns)}, Specific: {specific_score:.1f}"
        
        percentage = (score / criterion.max_score) * 100
        
        return EvaluationResult(
            criterion_name=criterion.name,
            score=score,
            max_possible=criterion.max_score,
            percentage=percentage,
            details=details,
            suggestions=suggestions,
            found_keywords=found_keywords,
            matched_patterns=matched_patterns
        )
    
    def _evaluate_specific_metric(self, text: str, metric_type: MetricType) -> float:
        """Specific evaluation based on metric type"""
        if metric_type == MetricType.CLARITY:
            # Evaluate clarity: short sentences, simple language
            sentences = text.split('.')
            avg_sentence_length = statistics.mean([len(s.split()) for s in sentences if s.strip()])
            clarity_score = max(0, 3 - (avg_sentence_length - 15) * 0.1)  # Penalize very long sentences
            return min(clarity_score, 3.0)
        
        elif metric_type == MetricType.COMPLETENESS:
            # Evaluate completeness: presence of numbers, dates, metrics
            has_numbers = bool(re.search(r'\d+', text))
            has_percentages = bool(re.search(r'\d+%', text))
            has_currency = bool(re.search(r'\$[\d,]+', text))
            completeness_score = sum([has_numbers, has_percentages, has_currency]) * 1.0
            return min(completeness_score, 3.0)
        
        elif metric_type == MetricType.ACTION_ORIENTATION:
            # Evaluate action orientation: action verbs, imperatives
            action_verbs = ["implement", "execute", "prioritize", "focus", "invest", "develop", "improve"]
            action_count = sum(1 for verb in action_verbs if verb in text.lower())
            action_score = min(action_count * 0.5, 3.0)
            return action_score
        
        else:
            # Default score for other types
            return 1.5
    
    def _calculate_grade(self, percentage: float) -> str:
        """Calculate grade based on percentage"""
        if percentage >= 90:
            return "A+"
        elif percentage >= 85:
            return "A"
        elif percentage >= 80:
            return "A-"
        elif percentage >= 75:
            return "B+"
        elif percentage >= 70:
            return "B"
        elif percentage >= 65:
            return "B-"
        elif percentage >= 60:
            return "C+"
        elif percentage >= 55:
            return "C"
        elif percentage >= 50:
            return "C-"
        else:
            return "D"
    
    def _generate_insights(self, results: List[EvaluationResult]) -> Tuple[List[str], List[str], List[str]]:
        """Generate insights about strengths, weaknesses and recommendations"""
        strengths = []
        weaknesses = []
        recommendations = []
        
        for result in results:
            if result.percentage >= 80:
                strengths.append(f"Strong {result.criterion_name.lower()} ({result.percentage:.1f}%)")
            elif result.percentage < 60:
                weaknesses.append(f"Weak {result.criterion_name.lower()} ({result.percentage:.1f}%)")
                recommendations.extend(result.suggestions[:2])  # Maximum 2 suggestions per criterion
        
        # Limit lists to maintain conciseness
        strengths = strengths[:5]
        weaknesses = weaknesses[:5]
        recommendations = recommendations[:8]
        
        return strengths, weaknesses, recommendations
    
    def _assess_business_readiness(self, results: List[EvaluationResult], overall_percentage: float) -> bool:
        """Assess if summary is ready for executive presentation"""
        # Criteria for readiness
        critical_criteria_ok = all(
            result.percentage >= 70 
            for result in results 
            if any(criterion.name == result.criterion_name and criterion.severity == SeverityLevel.CRITICAL 
                  for criterion in self.criteria)
        )
        
        overall_ok = overall_percentage >= 70
        
        return critical_criteria_ok and overall_ok
    
    def _generate_criterion_suggestions(self, criterion: BusinessCriterion, 
                                      found_keywords: List[str], 
                                      matched_patterns: List[str], 
                                      score: float) -> List[str]:
        """Generate specific suggestions to improve a criterion"""
        suggestions = []
        
        if score < 5.0:  # Low score
            if criterion.metric_type == MetricType.CLARITY:
                suggestions.append("Use shorter, clearer sentences for better executive readability")
                suggestions.append("Include specific action verbs (recommend, implement, prioritize)")
            
            elif criterion.metric_type == MetricType.COMPLETENESS:
                suggestions.append("Include more quantitative data and specific metrics")
                suggestions.append("Add percentages, dollar amounts, or growth rates")
            
            elif criterion.metric_type == MetricType.ACTION_ORIENTATION:
                suggestions.append("Add clear next steps and action items")
                suggestions.append("Use more decisive language (should, must, recommend)")
            
            elif criterion.metric_type == MetricType.EXECUTIVE_LEVEL:
                suggestions.append("Focus on strategic implications rather than operational details")
                suggestions.append("Use executive-level terminology and concepts")
        
        return suggestions
    
    def get_criteria_summary(self) -> Dict[str, Any]:
        """Return summary of configured criteria"""
        return {
            "total_criteria": len(self.criteria),
            "criteria_by_severity": {
                severity.value: len([c for c in self.criteria if c.severity == severity])
                for severity in SeverityLevel
            },
            "criteria_by_type": {
                metric_type.value: len([c for c in self.criteria if c.metric_type == metric_type])
                for metric_type in MetricType
            },
            "total_weight": sum(c.weight for c in self.criteria)
        }

# Global instance for use in other modules
business_evaluator = BusinessCriteriaEvaluator()

def evaluate_executive_summary(summary_text: str, summary_id: str = None) -> ComprehensiveEvaluation:
    """Utility function for quick evaluation"""
    return business_evaluator.evaluate_summary(summary_text, summary_id)
