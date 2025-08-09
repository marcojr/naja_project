"""
Flyte Serialization Module (Item 3.3)

Implements Flyte-compatible data types and serialization for the NAJA data pipeline.
Converts validation results and business data into Flyte workflows for distributed processing.
"""

from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import json

from flytekit import task, workflow, Resources, dynamic
from flytekit.types.file import FlyteFile
from flytekit.types.directory import FlyteDirectory
from flytekit.types.structured import StructuredDataset
from flytekit.core.annotation import FlyteAnnotation
from flytekit.core.context_manager import FlyteContext
from flytekit.core.type_engine import TypeEngine

from .models import (
    BusinessDataType,
    ValidationResult,
    ProcessingMetrics,
    UploadStatus,
    FileMetadata
)


class FlyteDataType(str, Enum):
    """Flyte-compatible data type classifications"""
    STRUCTURED_DATA = "structured_data"
    VALIDATION_RESULT = "validation_result"
    BUSINESS_INSIGHTS = "business_insights"
    FILE_METADATA = "file_metadata"
    PROCESSING_METRICS = "processing_metrics"


@dataclass
class FlyteValidationResult:
    """
    Flyte-serializable validation result
    
    This class converts our ValidationResult to a format that can be
    passed between Flyte tasks in distributed workflows.
    """
    is_valid: bool
    status: str
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    
    # Metrics as simple types (Flyte-compatible)
    total_rows: int = 0
    valid_rows: int = 0
    processing_time_seconds: float = 0.0
    memory_usage_mb: float = 0.0
    
    # Business data information
    business_data_type: str = ""
    file_type: str = ""
    
    # Additional validation details (JSON serialized)
    structure_valid: bool = True
    data_quality_valid: bool = True
    business_rules_valid: bool = True
    column_statistics: str = ""  # JSON string
    violations_summary: str = ""  # JSON string
    
    # Processing context
    upload_id: str = ""
    processing_timestamp: str = ""
    
    @classmethod
    def from_validation_result(
        cls, 
        validation_result: ValidationResult, 
        upload_id: str,
        business_data_type: BusinessDataType,
        file_type: str = "csv"
    ) -> "FlyteValidationResult":
        """Convert ValidationResult to Flyte-compatible format"""
        
        return cls(
            is_valid=validation_result.is_valid,
            status=validation_result.status,
            errors=validation_result.errors,
            warnings=validation_result.warnings,
            
            total_rows=validation_result.metrics.total_rows,
            valid_rows=validation_result.metrics.valid_rows,
            processing_time_seconds=validation_result.metrics.processing_time_seconds,
            memory_usage_mb=validation_result.metrics.memory_usage_mb,
            
            business_data_type=business_data_type.value,
            file_type=file_type,
            
            structure_valid=validation_result.details.get("structure_valid", True),
            data_quality_valid=validation_result.details.get("data_quality_valid", True),
            business_rules_valid=validation_result.details.get("business_rules_valid", True),
            column_statistics=json.dumps(validation_result.details.get("column_statistics", {})),
            violations_summary=json.dumps(validation_result.details.get("violations_by_type", {})),
            
            upload_id=upload_id,
            processing_timestamp=datetime.utcnow().isoformat()
        )
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return {
            "is_valid": self.is_valid,
            "status": self.status,
            "errors": self.errors,
            "warnings": self.warnings,
            "metrics": {
                "total_rows": self.total_rows,
                "valid_rows": self.valid_rows,
                "processing_time_seconds": self.processing_time_seconds,
                "memory_usage_mb": self.memory_usage_mb
            },
            "business_context": {
                "business_data_type": self.business_data_type,
                "file_type": self.file_type,
                "upload_id": self.upload_id,
                "processing_timestamp": self.processing_timestamp
            },
            "validation_details": {
                "structure_valid": self.structure_valid,
                "data_quality_valid": self.data_quality_valid,
                "business_rules_valid": self.business_rules_valid,
                "column_statistics": json.loads(self.column_statistics) if self.column_statistics else {},
                "violations_summary": json.loads(self.violations_summary) if self.violations_summary else {}
            }
        }


@dataclass
class FlyteBusinessInsights:
    """
    Flyte-serializable business insights
    
    Contains processed insights and recommendations from business data analysis.
    """
    insights: List[str] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)
    data_quality_score: float = 0.0
    confidence_level: float = 0.0
    
    # Business metrics
    key_metrics: str = ""  # JSON string
    trends: str = ""  # JSON string
    alerts: List[str] = field(default_factory=list)
    
    # Processing context
    business_data_type: str = ""
    generated_timestamp: str = ""
    processing_duration: float = 0.0
    
    @classmethod
    def create_from_validation(
        cls,
        validation_result: FlyteValidationResult,
        additional_insights: List[str] = None
    ) -> "FlyteBusinessInsights":
        """Generate business insights from validation results"""
        
        insights = []
        recommendations = []
        alerts = []
        
        # Generate insights based on validation
        if validation_result.is_valid:
            insights.append(f"Successfully validated {validation_result.total_rows} rows of {validation_result.business_data_type} data")
            
            # Data quality insights
            quality_score = (validation_result.valid_rows / validation_result.total_rows * 100) if validation_result.total_rows > 0 else 0
            insights.append(f"Data quality score: {quality_score:.1f}%")
            
            if quality_score >= 95:
                insights.append("Excellent data quality - ready for advanced analytics")
            elif quality_score >= 80:
                insights.append("Good data quality - suitable for most analysis")
                recommendations.append("Consider addressing minor data quality issues for improved accuracy")
            else:
                insights.append("Data quality needs improvement")
                recommendations.append("Review and clean data before proceeding with analysis")
                alerts.append("Low data quality detected - manual review recommended")
            
        else:
            insights.append("Data validation failed - requires attention before processing")
            recommendations.append("Address validation errors before proceeding")
            alerts.extend(validation_result.errors[:3])  # Top 3 errors
        
        # Add custom insights if provided
        if additional_insights:
            insights.extend(additional_insights)
        
        # Business-specific insights
        business_type = validation_result.business_data_type
        if business_type == "SALES_SUMMARY":
            insights.append("Sales data ready for revenue analysis and forecasting")
            recommendations.append("Consider segmentation analysis by region and product")
        elif business_type == "CUSTOMER_FEEDBACK":
            insights.append("Customer feedback data ready for sentiment analysis")
            recommendations.append("Implement automated response prioritization")
        elif business_type == "FINANCIAL_SUMMARY":
            insights.append("Financial data ready for compliance and performance analysis")
            recommendations.append("Ensure audit trail compliance before processing")
        
        return cls(
            insights=insights,
            recommendations=recommendations,
            data_quality_score=quality_score if validation_result.total_rows > 0 else 0.0,
            confidence_level=0.95 if validation_result.is_valid else 0.3,
            
            key_metrics=json.dumps({
                "total_rows": validation_result.total_rows,
                "valid_rows": validation_result.valid_rows,
                "error_count": len(validation_result.errors),
                "warning_count": len(validation_result.warnings)
            }),
            
            trends=json.dumps({
                "validation_success_rate": quality_score,
                "processing_efficiency": 100.0 / max(validation_result.processing_time_seconds, 0.1)
            }),
            
            alerts=alerts,
            business_data_type=validation_result.business_data_type,
            generated_timestamp=datetime.utcnow().isoformat(),
            processing_duration=validation_result.processing_time_seconds
        )


@dataclass
class FlyteMCPTaskConfig:
    """
    Configuration for MCP service task execution
    
    Defines which MCP services to use and how to route data.
    """
    target_services: List[str] = field(default_factory=list)
    parallel_execution: bool = True
    timeout_seconds: int = 300
    retry_attempts: int = 3
    
    # Service-specific configurations
    nlp_config: str = ""  # JSON string
    knowledge_config: str = ""  # JSON string
    data_processor_config: str = ""  # JSON string
    
    # Resource requirements
    cpu_limit: str = "1000m"
    memory_limit: str = "2Gi"
    gpu_required: bool = False
    
    @classmethod
    def create_for_business_type(cls, business_data_type: str) -> "FlyteMCPTaskConfig":
        """Create optimized MCP configuration for business data type"""
        
        config = cls()
        
        if business_data_type == "CUSTOMER_FEEDBACK":
            config.target_services = ["nlp-service", "knowledge-graph", "insights-engine"]
            config.nlp_config = json.dumps({
                "enable_sentiment_analysis": True,
                "enable_topic_extraction": True,
                "language": "en"
            })
            config.cpu_limit = "2000m"
            config.memory_limit = "4Gi"
            
        elif business_data_type == "SALES_SUMMARY":
            config.target_services = ["data-processor", "insights-engine", "workflow-orchestrator"]
            config.data_processor_config = json.dumps({
                "enable_forecasting": True,
                "aggregation_level": "daily",
                "seasonality_detection": True
            })
            
        elif business_data_type == "FINANCIAL_SUMMARY":
            config.target_services = ["data-processor", "compliance-service", "insights-engine"]
            config.parallel_execution = False  # Sequential for compliance
            config.timeout_seconds = 600  # Longer timeout for compliance checks
            
        elif business_data_type in ["MARKET_RESEARCH", "PRODUCT_ANALYSIS"]:
            config.target_services = ["nlp-service", "data-processor", "insights-engine"]
            config.gpu_required = True  # For advanced analytics
            config.memory_limit = "8Gi"
            
        else:
            # Default configuration
            config.target_services = ["data-processor", "insights-engine"]
        
        return config


# Flyte Tasks for NAJA Pipeline
@task(
    cache=True,
    cache_version="1.0",
    requests=Resources(cpu="500m", mem="1Gi"),
    limits=Resources(cpu="1000m", mem="2Gi")
)
def validate_uploaded_file(
    file_path: FlyteFile,
    business_data_type: str,
    upload_id: str
) -> FlyteValidationResult:
    """
    Flyte task for CSV validation
    
    This task wraps our CSV validator in a Flyte-compatible format
    for distributed execution.
    """
    
    # Import here to avoid dependency issues in Flyte worker nodes
    from .csv_validator import CSVValidator
    import asyncio
    
    # Initialize validator
    validator = CSVValidator()
    
    # Convert business data type
    business_type = BusinessDataType(business_data_type)
    
    # Run validation (sync wrapper for async function)
    async def run_validation():
        return await validator.validate_csv(
            file_path.path,
            business_type,
            sample_rows=10000
        )
    
    # Execute validation
    validation_result = asyncio.run(run_validation())
    
    # Convert to Flyte format
    flyte_result = FlyteValidationResult.from_validation_result(
        validation_result,
        upload_id,
        business_type,
        "csv"
    )
    
    return flyte_result


@task(
    requests=Resources(cpu="500m", mem="1Gi"),
    limits=Resources(cpu="1000m", mem="2Gi")
)
def generate_business_insights(
    validation_result: FlyteValidationResult,
    custom_insights: List[str] = None
) -> FlyteBusinessInsights:
    """
    Flyte task for generating business insights
    
    Analyzes validation results and generates actionable business insights.
    """
    
    return FlyteBusinessInsights.create_from_validation(
        validation_result,
        custom_insights or []
    )


@task(
    requests=Resources(cpu="1000m", mem="2Gi"),
    limits=Resources(cpu="2000m", mem="4Gi"),
    timeout=600  # 10 minutes
)
def process_with_mcp_services(
    validation_result: FlyteValidationResult,
    mcp_config: FlyteMCPTaskConfig
) -> Dict[str, Any]:
    """
    Flyte task for MCP service integration
    
    Routes validated data to appropriate MCP services for processing.
    """
    
    # Simulate MCP service calls (replace with actual implementation)
    results = {}
    
    for service in mcp_config.target_services:
        # Mock service call - replace with actual MCP client
        service_result = {
            "service": service,
            "status": "completed",
            "processing_time": 2.5,
            "results": {
                "processed_rows": validation_result.total_rows,
                "confidence": 0.85,
                "insights_generated": 5
            }
        }
        
        results[service] = service_result
    
    return {
        "mcp_results": results,
        "overall_status": "completed",
        "total_processing_time": sum(r.get("processing_time", 0) for r in results.values()),
        "processed_timestamp": datetime.utcnow().isoformat()
    }


# Dynamic Workflow for Conditional Processing
@dynamic
def conditional_mcp_processing(
    validation_result: FlyteValidationResult
) -> Dict[str, Any]:
    """
    Dynamic workflow that adapts based on validation results
    
    Only processes valid data through MCP services.
    """
    
    if not validation_result.is_valid:
        # Return early for invalid data
        return {
            "status": "skipped",
            "reason": "validation_failed",
            "errors": validation_result.errors
        }
    
    # Create MCP configuration based on business type
    mcp_config = FlyteMCPTaskConfig.create_for_business_type(
        validation_result.business_data_type
    )
    
    # Process with MCP services
    mcp_results = process_with_mcp_services(
        validation_result=validation_result,
        mcp_config=mcp_config
    )
    
    return mcp_results


# Main NAJA Data Pipeline Workflow
@workflow
def naja_data_pipeline(
    file_path: FlyteFile,
    business_data_type: str,
    upload_id: str,
    enable_mcp_processing: bool = True,
    custom_insights: List[str] = None
) -> Dict[str, Any]:
    """
    Complete NAJA data processing pipeline
    
    This workflow orchestrates the entire data processing flow:
    1. File validation (Item 3.2)
    2. Business insights generation
    3. MCP service processing (conditional)
    4. Results aggregation
    
    Args:
        file_path: Path to uploaded file
        business_data_type: Type of business data
        upload_id: Unique upload identifier
        enable_mcp_processing: Whether to process with MCP services
        custom_insights: Additional insights to include
        
    Returns:
        Complete processing results
    """
    
    # Step 1: Validate the uploaded file
    validation_result = validate_uploaded_file(
        file_path=file_path,
        business_data_type=business_data_type,
        upload_id=upload_id
    )
    
    # Step 2: Generate business insights
    business_insights = generate_business_insights(
        validation_result=validation_result,
        custom_insights=custom_insights or []
    )
    
    # Step 3: Conditional MCP processing
    mcp_results = {}
    if enable_mcp_processing:
        mcp_results = conditional_mcp_processing(validation_result)
    
    # Step 4: Aggregate final results
    final_results = {
        "upload_id": upload_id,
        "business_data_type": business_data_type,
        "validation": validation_result.to_dict(),
        "insights": {
            "insights": business_insights.insights,
            "recommendations": business_insights.recommendations,
            "data_quality_score": business_insights.data_quality_score,
            "confidence_level": business_insights.confidence_level,
            "alerts": business_insights.alerts
        },
        "mcp_processing": mcp_results,
        "pipeline_status": "completed" if validation_result.is_valid else "validation_failed",
        "completion_timestamp": datetime.utcnow().isoformat()
    }
    
    return final_results


# Utility Functions for Serialization
class FlyteSerializationUtils:
    """Utility functions for Flyte serialization and deserialization"""
    
    @staticmethod
    def serialize_for_storage(data: Any) -> str:
        """Serialize complex data structures for Flyte storage"""
        if hasattr(data, 'to_dict'):
            return json.dumps(data.to_dict())
        elif hasattr(data, '__dict__'):
            return json.dumps(data.__dict__)
        else:
            return json.dumps(data)
    
    @staticmethod
    def deserialize_from_storage(data_str: str, target_class=None) -> Any:
        """Deserialize data from Flyte storage"""
        data = json.loads(data_str)
        
        if target_class and hasattr(target_class, 'from_dict'):
            return target_class.from_dict(data)
        
        return data
    
    @staticmethod
    def create_flyte_file_reference(local_path: str) -> FlyteFile:
        """Create a Flyte file reference from local path"""
        return FlyteFile(path=local_path)
    
    @staticmethod
    def get_resource_config(business_data_type: str) -> Resources:
        """Get optimized resource configuration for business data type"""
        
        configs = {
            "CUSTOMER_FEEDBACK": Resources(cpu="2000m", mem="4Gi"),
            "SALES_SUMMARY": Resources(cpu="1500m", mem="3Gi"),
            "FINANCIAL_SUMMARY": Resources(cpu="1000m", mem="2Gi"),
            "MARKET_RESEARCH": Resources(cpu="2000m", mem="8Gi"),
            "PRODUCT_ANALYSIS": Resources(cpu="2000m", mem="6Gi"),
        }
        
        return configs.get(business_data_type, Resources(cpu="1000m", mem="2Gi"))
