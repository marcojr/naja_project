"""
Quality Evaluator Service - MCP System
Handles data quality assessment, validation and scoring
"""
import logging
import asyncio
import json
import statistics
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union, Tuple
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
from contracts.settings import QualityEvaluatorSettings

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Define specific request/response models for Quality Evaluator
class QualityEvaluationRequest(BaseRequest):
    """Request for quality evaluation"""
    content: Dict[str, Any]
    data_type: BusinessDataType
    evaluation_criteria: Optional[List[str]] = None
    strict_mode: bool = False

class QualityDimension(str):
    """Quality dimension identifiers"""
    COMPLETENESS = "completeness"
    ACCURACY = "accuracy"
    CONSISTENCY = "consistency"
    VALIDITY = "validity"
    TIMELINESS = "timeliness"
    RELEVANCE = "relevance"

class QualityScore:
    """Individual quality score for a dimension"""
    def __init__(self, dimension: str, score: float, max_score: float = 100.0, 
                 details: Optional[str] = None, issues: Optional[List[str]] = None):
        self.dimension = dimension
        self.score = max(0.0, min(score, max_score))
        self.max_score = max_score
        self.percentage = (self.score / max_score) * 100
        self.details = details or ""
        self.issues = issues or []
        
    def to_dict(self) -> Dict[str, Any]:
        return {
            "dimension": self.dimension,
            "score": self.score,
            "max_score": self.max_score,
            "percentage": round(self.percentage, 1),
            "details": self.details,
            "issues": self.issues
        }

class QualityEvaluationResponse(BaseResponse):
    """Response from quality evaluation"""
    overall_score: Optional[float] = None
    quality_grade: Optional[str] = None  # A, B, C, D, F
    dimension_scores: Optional[Dict[str, Dict[str, Any]]] = None
    recommendations: Optional[List[str]] = None
    critical_issues: Optional[List[str]] = None
    evaluation_summary: Optional[str] = None

class DataQualityEvaluator:
    """Comprehensive data quality assessment engine"""
    
    def __init__(self):
        self.evaluation_history: Dict[str, Any] = {}
        self.quality_thresholds = {
            "excellent": 90.0,
            "good": 75.0,
            "fair": 60.0,
            "poor": 40.0
        }
        
        # Quality evaluation rules per data type
        self.evaluation_rules = {
            BusinessDataType.SALES_SUMMARY: {
                "required_fields": ["period", "total_sales"],
                "numeric_fields": ["total_sales", "growth_rate"],
                "date_fields": ["period"],
                "business_rules": [
                    ("total_sales", lambda x: x >= 0, "Sales cannot be negative"),
                    ("growth_rate", lambda x: x >= -100, "Growth rate cannot be less than -100%")
                ]
            },
            BusinessDataType.FINANCIAL_SUMMARY: {
                "required_fields": ["period", "revenue", "expenses"],
                "numeric_fields": ["revenue", "expenses", "profit"],
                "date_fields": ["period"],
                "business_rules": [
                    ("revenue", lambda x: x >= 0, "Revenue cannot be negative"),
                    ("expenses", lambda x: x >= 0, "Expenses cannot be negative")
                ]
            },
            BusinessDataType.CUSTOMER_FEEDBACK: {
                "required_fields": ["customer_id", "rating"],
                "numeric_fields": ["rating"],
                "text_fields": ["feedback_text"],
                "business_rules": [
                    ("rating", lambda x: 1 <= x <= 5, "Rating must be between 1 and 5"),
                    ("customer_id", lambda x: len(str(x)) >= 3, "Customer ID must be at least 3 characters")
                ]
            },
            BusinessDataType.QUARTERLY_REVIEW: {
                "required_fields": ["quarter", "year"],
                "numeric_fields": ["performance_score"],
                "business_rules": [
                    ("quarter", lambda x: str(x).upper() in ["Q1", "Q2", "Q3", "Q4"], "Quarter must be Q1, Q2, Q3, or Q4"),
                    ("year", lambda x: 2020 <= int(x) <= 2030, "Year must be between 2020 and 2030")
                ]
            }
        }
    
    def _evaluate_completeness(self, content: Dict[str, Any], data_type: BusinessDataType) -> QualityScore:
        """Evaluate data completeness"""
        rules = self.evaluation_rules.get(data_type, {})
        required_fields = rules.get("required_fields", [])
        
        if not required_fields:
            return QualityScore(QualityDimension.COMPLETENESS, 100, details="No required fields defined")
        
        missing_fields = [field for field in required_fields if field not in content or content[field] is None]
        empty_fields = [field for field in required_fields if field in content and str(content[field]).strip() == ""]
        
        total_required = len(required_fields)
        total_missing = len(missing_fields) + len(empty_fields)
        
        score = ((total_required - total_missing) / total_required) * 100
        
        issues = []
        if missing_fields:
            issues.append(f"Missing fields: {', '.join(missing_fields)}")
        if empty_fields:
            issues.append(f"Empty fields: {', '.join(empty_fields)}")
        
        details = f"Found {total_required - total_missing}/{total_required} required fields"
        
        return QualityScore(QualityDimension.COMPLETENESS, score, details=details, issues=issues)
    
    def _evaluate_validity(self, content: Dict[str, Any], data_type: BusinessDataType) -> QualityScore:
        """Evaluate data validity against business rules"""
        rules = self.evaluation_rules.get(data_type, {})
        business_rules = rules.get("business_rules", [])
        
        if not business_rules:
            return QualityScore(QualityDimension.VALIDITY, 100, details="No business rules defined")
        
        total_rules = len(business_rules)
        passed_rules = 0
        issues = []
        
        for field, rule_func, error_msg in business_rules:
            if field in content:
                try:
                    if rule_func(content[field]):
                        passed_rules += 1
                    else:
                        issues.append(f"{field}: {error_msg}")
                except Exception as e:
                    issues.append(f"{field}: Validation error - {str(e)}")
            else:
                issues.append(f"{field}: Field not present for validation")
        
        score = (passed_rules / total_rules) * 100
        details = f"Passed {passed_rules}/{total_rules} business rules"
        
        return QualityScore(QualityDimension.VALIDITY, score, details=details, issues=issues)
    
    def _evaluate_accuracy(self, content: Dict[str, Any], data_type: BusinessDataType) -> QualityScore:
        """Evaluate data accuracy based on type constraints and ranges"""
        rules = self.evaluation_rules.get(data_type, {})
        numeric_fields = rules.get("numeric_fields", [])
        text_fields = rules.get("text_fields", [])
        
        total_checks = 0
        passed_checks = 0
        issues = []
        
        # Check numeric fields
        for field in numeric_fields:
            if field in content:
                total_checks += 1
                try:
                    value = float(content[field])
                    # Check for reasonable ranges (this is simplified)
                    if data_type == BusinessDataType.FINANCIAL_SUMMARY and field in ["revenue", "expenses"]:
                        if 0 <= value <= 100000000:  # $100M max reasonable for this context
                            passed_checks += 1
                        else:
                            issues.append(f"{field}: Value {value} seems outside reasonable range")
                    elif data_type == BusinessDataType.CUSTOMER_FEEDBACK and field == "rating":
                        if 1 <= value <= 5:
                            passed_checks += 1
                        else:
                            issues.append(f"{field}: Rating {value} outside valid range 1-5")
                    else:
                        passed_checks += 1  # Default to valid for other cases
                except (ValueError, TypeError):
                    issues.append(f"{field}: Not a valid numeric value")
        
        # Check text fields
        for field in text_fields:
            if field in content:
                total_checks += 1
                text_value = str(content[field]).strip()
                if len(text_value) >= 10:  # Minimum meaningful text length
                    passed_checks += 1
                else:
                    issues.append(f"{field}: Text too short (minimum 10 characters)")
        
        if total_checks == 0:
            return QualityScore(QualityDimension.ACCURACY, 100, details="No accuracy checks defined")
        
        score = (passed_checks / total_checks) * 100
        details = f"Passed {passed_checks}/{total_checks} accuracy checks"
        
        return QualityScore(QualityDimension.ACCURACY, score, details=details, issues=issues)
    
    def _evaluate_consistency(self, content: Dict[str, Any], data_type: BusinessDataType) -> QualityScore:
        """Evaluate internal data consistency"""
        issues = []
        score = 100  # Start with perfect score
        
        if data_type == BusinessDataType.FINANCIAL_SUMMARY:
            # Check profit calculation consistency
            if all(field in content for field in ["revenue", "expenses", "profit"]):
                calculated_profit = content["revenue"] - content["expenses"]
                reported_profit = content["profit"]
                if abs(calculated_profit - reported_profit) > 0.01:  # Allow for rounding
                    issues.append(f"Profit inconsistency: calculated {calculated_profit}, reported {reported_profit}")
                    score -= 25
        
        elif data_type == BusinessDataType.SALES_SUMMARY:
            # Check transaction total consistency
            if "transactions" in content and "total_sales" in content:
                if isinstance(content["transactions"], list):
                    calculated_total = sum(t.get("amount", 0) for t in content["transactions"] if isinstance(t, dict))
                    reported_total = content["total_sales"]
                    if abs(calculated_total - reported_total) > 0.01:
                        issues.append(f"Sales total inconsistency: transaction sum {calculated_total}, reported {reported_total}")
                        score -= 30
        
        details = "Internal consistency checks completed"
        return QualityScore(QualityDimension.CONSISTENCY, score, details=details, issues=issues)
    
    def _evaluate_timeliness(self, content: Dict[str, Any], data_type: BusinessDataType) -> QualityScore:
        """Evaluate data timeliness"""
        score = 100
        issues = []
        
        # Check if data has timestamp information
        timestamp_fields = ["timestamp", "created_at", "date", "period"]
        found_timestamp = None
        
        for field in timestamp_fields:
            if field in content:
                found_timestamp = content[field]
                break
        
        if found_timestamp:
            try:
                # Try to parse various date formats
                if isinstance(found_timestamp, str):
                    if found_timestamp.startswith("Q") and len(found_timestamp) >= 6:  # Quarterly format like "Q1-2024"
                        # For quarterly data, consider current within last 2 quarters as timely
                        current_year = datetime.now().year
                        if str(current_year) in found_timestamp or str(current_year - 1) in found_timestamp:
                            score = 95
                        else:
                            score = 70
                            issues.append(f"Data period {found_timestamp} may be outdated")
                    else:
                        # Try to parse as ISO date
                        try:
                            data_date = datetime.fromisoformat(found_timestamp.replace('Z', '+00:00'))
                            days_old = (datetime.now() - data_date).days
                            if days_old <= 7:
                                score = 100
                            elif days_old <= 30:
                                score = 85
                            elif days_old <= 90:
                                score = 70
                            else:
                                score = 50
                                issues.append(f"Data is {days_old} days old")
                        except:
                            score = 80  # Can't parse, but timestamp exists
            except:
                score = 75
                issues.append("Timestamp field exists but cannot be parsed")
        else:
            score = 60
            issues.append("No timestamp information found")
        
        details = f"Timeliness evaluation based on available timestamp data"
        return QualityScore(QualityDimension.TIMELINESS, score, details=details, issues=issues)
    
    def _evaluate_relevance(self, content: Dict[str, Any], data_type: BusinessDataType) -> QualityScore:
        """Evaluate data relevance to business context"""
        score = 100
        issues = []
        
        # Check if data contains business-relevant information
        if data_type == BusinessDataType.SALES_SUMMARY:
            relevant_fields = ["total_sales", "growth_rate", "period", "transactions"]
            found_relevant = sum(1 for field in relevant_fields if field in content)
            score = (found_relevant / len(relevant_fields)) * 100
            
        elif data_type == BusinessDataType.FINANCIAL_SUMMARY:
            relevant_fields = ["revenue", "expenses", "profit", "period"]
            found_relevant = sum(1 for field in relevant_fields if field in content)
            score = (found_relevant / len(relevant_fields)) * 100
            
        elif data_type == BusinessDataType.CUSTOMER_FEEDBACK:
            relevant_fields = ["rating", "feedback_text", "customer_id"]
            found_relevant = sum(1 for field in relevant_fields if field in content)
            score = (found_relevant / len(relevant_fields)) * 100
        
        # Check for meaningless or test data
        for key, value in content.items():
            if isinstance(value, str):
                test_indicators = ["test", "dummy", "example", "lorem ipsum", "xxx"]
                if any(indicator in str(value).lower() for indicator in test_indicators):
                    score -= 20
                    issues.append(f"Field {key} contains test/placeholder data")
        
        details = "Relevance evaluation based on business context"
        return QualityScore(QualityDimension.RELEVANCE, max(score, 0), details=details, issues=issues)
    
    def _calculate_overall_score(self, dimension_scores: List[QualityScore]) -> Tuple[float, str]:
        """Calculate overall quality score and grade"""
        if not dimension_scores:
            return 0.0, "F"
        
        # Weighted average (some dimensions more important)
        weights = {
            QualityDimension.COMPLETENESS: 0.25,
            QualityDimension.VALIDITY: 0.25,
            QualityDimension.ACCURACY: 0.20,
            QualityDimension.CONSISTENCY: 0.15,
            QualityDimension.TIMELINESS: 0.10,
            QualityDimension.RELEVANCE: 0.05
        }
        
        weighted_sum = 0
        total_weight = 0
        
        for score in dimension_scores:
            weight = weights.get(score.dimension, 0.1)
            weighted_sum += score.percentage * weight
            total_weight += weight
        
        overall_score = weighted_sum / total_weight if total_weight > 0 else 0
        
        # Assign grade
        if overall_score >= self.quality_thresholds["excellent"]:
            grade = "A"
        elif overall_score >= self.quality_thresholds["good"]:
            grade = "B"
        elif overall_score >= self.quality_thresholds["fair"]:
            grade = "C"
        elif overall_score >= self.quality_thresholds["poor"]:
            grade = "D"
        else:
            grade = "F"
        
        return overall_score, grade
    
    def _generate_recommendations(self, dimension_scores: List[QualityScore], 
                                overall_score: float) -> List[str]:
        """Generate improvement recommendations"""
        recommendations = []
        
        # Priority recommendations based on lowest scores
        low_scores = [score for score in dimension_scores if score.percentage < 75]
        low_scores.sort(key=lambda x: x.percentage)
        
        for score in low_scores:
            if score.dimension == QualityDimension.COMPLETENESS:
                recommendations.append("Ensure all required fields are populated before processing")
            elif score.dimension == QualityDimension.VALIDITY:
                recommendations.append("Review and correct business rule violations")
            elif score.dimension == QualityDimension.ACCURACY:
                recommendations.append("Validate numeric ranges and text field lengths")
            elif score.dimension == QualityDimension.CONSISTENCY:
                recommendations.append("Check calculations and ensure internal data consistency")
            elif score.dimension == QualityDimension.TIMELINESS:
                recommendations.append("Update data more frequently to maintain currency")
            elif score.dimension == QualityDimension.RELEVANCE:
                recommendations.append("Remove test data and ensure business relevance")
        
        # Overall recommendations
        if overall_score < 60:
            recommendations.append("Consider comprehensive data quality improvement program")
        elif overall_score < 80:
            recommendations.append("Focus on addressing the lowest-scoring quality dimensions")
        
        return recommendations[:5]  # Limit to top 5 recommendations
    
    async def evaluate_quality(self, request: QualityEvaluationRequest) -> QualityEvaluationResponse:
        """Perform comprehensive quality evaluation"""
        request_id = request.request_id
        
        try:
            logger.info(f"Evaluating quality for request: {request_id}")
            
            # Store request start
            self.evaluation_history[request_id] = {
                "start_time": datetime.now(),
                "data_type": request.data_type,
                "strict_mode": request.strict_mode,
                "status": ProcessingStatus.PROCESSING
            }
            
            # Perform all quality evaluations
            dimension_scores = [
                self._evaluate_completeness(request.content, request.data_type),
                self._evaluate_validity(request.content, request.data_type),
                self._evaluate_accuracy(request.content, request.data_type),
                self._evaluate_consistency(request.content, request.data_type),
                self._evaluate_timeliness(request.content, request.data_type),
                self._evaluate_relevance(request.content, request.data_type)
            ]
            
            # Calculate overall score and grade
            overall_score, quality_grade = self._calculate_overall_score(dimension_scores)
            
            # Generate recommendations
            recommendations = self._generate_recommendations(dimension_scores, overall_score)
            
            # Collect critical issues
            critical_issues = []
            for score in dimension_scores:
                if score.percentage < 50:  # Critical threshold
                    critical_issues.extend(score.issues)
            
            # Create evaluation summary
            summary = f"Quality Grade: {quality_grade} ({overall_score:.1f}%). "
            if quality_grade in ["A", "B"]:
                summary += "Data quality meets high standards."
            elif quality_grade == "C":
                summary += "Data quality is acceptable but has room for improvement."
            else:
                summary += "Data quality requires significant improvement."
            
            # Calculate processing time
            processing_time = (datetime.now() - self.evaluation_history[request_id]["start_time"]).total_seconds()
            
            # Update history
            self.evaluation_history[request_id].update({
                "end_time": datetime.now(),
                "status": ProcessingStatus.COMPLETED,
                "overall_score": overall_score,
                "quality_grade": quality_grade,
                "critical_issues_count": len(critical_issues)
            })
            
            logger.info(f"Quality evaluation completed for request: {request_id} - Grade: {quality_grade}")
            
            return QualityEvaluationResponse(
                request_id=request_id,
                status=ProcessingStatus.COMPLETED,
                overall_score=overall_score,
                quality_grade=quality_grade,
                dimension_scores={score.dimension: score.to_dict() for score in dimension_scores},
                recommendations=recommendations,
                critical_issues=critical_issues,
                evaluation_summary=summary,
                processing_time_ms=int(processing_time * 1000)
            )
            
        except Exception as e:
            error_msg = str(e)
            logger.error(f"Error evaluating quality for request {request_id}: {error_msg}")
            
            # Update history with error
            if request_id in self.evaluation_history:
                processing_time = (datetime.now() - self.evaluation_history[request_id]["start_time"]).total_seconds()
                self.evaluation_history[request_id].update({
                    "end_time": datetime.now(),
                    "status": ProcessingStatus.FAILED,
                    "error": error_msg
                })
            
            return QualityEvaluationResponse(
                request_id=request_id,
                status=ProcessingStatus.FAILED,
                message=error_msg,
                processing_time_ms=int(processing_time * 1000) if request_id in self.evaluation_history else 0
            )

# Global service instance
evaluator = DataQualityEvaluator()
settings = QualityEvaluatorSettings()

# Service registration with Service Registry
async def register_with_service_registry():
    """Register this service with the Service Registry"""
    registration = ServiceRegistration(
        service_id=f"quality-evaluator-{settings.service_port}",
        service_type=ServiceType.QUALITY_EVALUATION,
        host=settings.service_host,
        port=settings.service_port,
        endpoints={
            "evaluate": f"http://{settings.service_host}:{settings.service_port}/evaluate",
            "health": f"http://{settings.service_host}:{settings.service_port}/health",
            "status": f"http://{settings.service_host}:{settings.service_port}/status"
        },
        metadata={
            "version": "1.0.0",
            "supported_data_types": [dt.value for dt in BusinessDataType],
            "quality_dimensions": ["completeness", "validity", "accuracy", "consistency", "timeliness", "relevance"],
            "evaluation_modes": ["standard", "strict"]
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
                    json={"service_id": f"quality-evaluator-{settings.service_port}"},
                    timeout=10.0
                )
        except Exception as e:
            logger.warning(f"Heartbeat failed: {e}")
        
        await asyncio.sleep(30)  # Send heartbeat every 30 seconds

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan management"""
    # Startup
    logger.info("Starting Quality Evaluator Service...")
    await register_with_service_registry()
    
    # Start heartbeat task
    heartbeat_task = asyncio.create_task(send_heartbeat())
    
    yield
    
    # Shutdown
    logger.info("Shutting down Quality Evaluator Service...")
    heartbeat_task.cancel()
    try:
        await heartbeat_task
    except asyncio.CancelledError:
        pass

# FastAPI application
app = FastAPI(
    title="Quality Evaluator Service",
    description="MCP Quality Evaluator for data quality assessment",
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

@app.post("/evaluate", response_model=QualityEvaluationResponse)
async def evaluate_quality_endpoint(request: QualityEvaluationRequest):
    """Perform comprehensive quality evaluation"""
    return await evaluator.evaluate_quality(request)

@app.get("/quality-dimensions")
async def get_quality_dimensions():
    """Get available quality dimensions and their descriptions"""
    return {
        "dimensions": [
            {
                "name": QualityDimension.COMPLETENESS,
                "description": "Measures whether all required data fields are present and populated"
            },
            {
                "name": QualityDimension.VALIDITY,
                "description": "Validates data against business rules and constraints"
            },
            {
                "name": QualityDimension.ACCURACY,
                "description": "Checks data values are within expected ranges and formats"
            },
            {
                "name": QualityDimension.CONSISTENCY,
                "description": "Ensures internal calculations and relationships are coherent"
            },
            {
                "name": QualityDimension.TIMELINESS,
                "description": "Evaluates if data is current and up-to-date"
            },
            {
                "name": QualityDimension.RELEVANCE,
                "description": "Assesses business relevance and absence of test data"
            }
        ]
    }

@app.get("/thresholds")
async def get_quality_thresholds():
    """Get quality score thresholds and grading system"""
    return {
        "grading_system": {
            "A": f"≥{evaluator.quality_thresholds['excellent']}% - Excellent",
            "B": f"≥{evaluator.quality_thresholds['good']}% - Good",
            "C": f"≥{evaluator.quality_thresholds['fair']}% - Fair",
            "D": f"≥{evaluator.quality_thresholds['poor']}% - Poor",
            "F": f"<{evaluator.quality_thresholds['poor']}% - Failing"
        },
        "thresholds": evaluator.quality_thresholds
    }

@app.get("/rules/{data_type}")
async def get_evaluation_rules(data_type: str):
    """Get evaluation rules for specific data type"""
    try:
        dt = BusinessDataType(data_type)
        rules = evaluator.evaluation_rules.get(dt, {})
        return {
            "data_type": data_type,
            "rules": rules
        }
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid data type: {data_type}")

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "quality-evaluator",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0"
    }

@app.get("/status")
async def get_status():
    """Get service status and statistics"""
    total_evaluations = len(evaluator.evaluation_history)
    completed = sum(1 for h in evaluator.evaluation_history.values() 
                   if h.get("status") == ProcessingStatus.COMPLETED)
    failed = sum(1 for h in evaluator.evaluation_history.values() 
                if h.get("status") == ProcessingStatus.FAILED)
    
    # Grade distribution
    grade_distribution = {}
    for h in evaluator.evaluation_history.values():
        grade = h.get("quality_grade", "unknown")
        grade_distribution[grade] = grade_distribution.get(grade, 0) + 1
    
    # Average quality score
    scores = [h.get("overall_score", 0) for h in evaluator.evaluation_history.values() 
              if h.get("overall_score") is not None]
    avg_score = statistics.mean(scores) if scores else 0
    
    return {
        "service": "quality-evaluator",
        "status": ServiceStatus.HEALTHY,
        "statistics": {
            "total_evaluations": total_evaluations,
            "completed_evaluations": completed,
            "failed_evaluations": failed,
            "success_rate": completed / total_evaluations if total_evaluations > 0 else 0,
            "average_quality_score": round(avg_score, 1),
            "grade_distribution": grade_distribution,
            "quality_dimensions": 6
        },
        "supported_data_types": [dt.value for dt in BusinessDataType],
        "quality_dimensions": ["completeness", "validity", "accuracy", "consistency", "timeliness", "relevance"],
        "uptime": datetime.now().isoformat(),
        "memory_usage": len(str(evaluator.evaluation_history))
    }

@app.get("/history/{request_id}")
async def get_evaluation_history(request_id: str):
    """Get evaluation history for a specific request"""
    if request_id not in evaluator.evaluation_history:
        raise HTTPException(status_code=404, detail="Request ID not found")
    
    return evaluator.evaluation_history[request_id]

@app.get("/history")
async def get_all_evaluation_history():
    """Get all evaluation history"""
    return {
        "total_evaluations": len(evaluator.evaluation_history),
        "history": evaluator.evaluation_history
    }

if __name__ == "__main__":
    import uvicorn
    
    logger.info(f"Starting Quality Evaluator Service on {settings.service_host}:{settings.service_port}")
    uvicorn.run(
        app,
        host=settings.service_host,
        port=settings.service_port,
        log_level="info"
    )
