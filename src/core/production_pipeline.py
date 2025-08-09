"""
NAJA Phase 4.4: Production Pipeline
===================================

Production-ready business summarization pipeline with Flyte workflow integration.
Implements scalable, monitored, and resilient business intelligence pipeline.
"""

import asyncio
import json
import time
from typing import Dict, Any, List, Optional, Union
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
import logging
from pathlib import Path

# Configure logging FIRST
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Production workflow system - Flyte-compatible but works without it
try:
    from flytekit import task, workflow, Resources, dynamic
    from flytekit.types.file import FlyteFile
    from flytekit.types.directory import FlyteDirectory
    from flytekit.configuration import Config
    FLYTE_AVAILABLE = True
    logger.info("✅ Flyte available - production workflow mode enabled")
except ImportError:
    FLYTE_AVAILABLE = False
    logger.info("ℹ️  Flyte not available - using standalone production mode")

from .context_enhancement import ContextEnhancedSummarizer, EnhancedSummaryResult
from .dynamic_prompts import BusinessDataType, SummaryStyle

@dataclass
class PipelineConfig:
    """Configuration for production pipeline"""
    max_workers: int = 4
    timeout_seconds: int = 300
    retry_attempts: int = 3
    batch_size: int = 10
    enable_monitoring: bool = True
    output_directory: str = "production_summaries"
    quality_threshold: float = 0.8

@dataclass
class BusinessDataBatch:
    """Batch of business data for processing"""
    batch_id: str
    data_items: List[Dict[str, Any]]
    data_type: BusinessDataType
    style: SummaryStyle
    processing_timestamp: datetime
    source_system: str
    priority: int = 5  # 1=high, 5=normal, 10=low

@dataclass
class PipelineResult:
    """Result of pipeline processing"""
    batch_id: str
    total_items: int
    successful_items: int
    failed_items: int
    processing_time: float
    average_confidence: float
    summaries: List[EnhancedSummaryResult]
    errors: List[Dict[str, Any]]
    metadata: Dict[str, Any]

class ProductionMonitor:
    """Production monitoring and metrics collection"""
    
    def __init__(self):
        self.metrics = {
            "total_batches": 0,
            "total_summaries": 0,
            "total_errors": 0,
            "average_processing_time": 0.0,
            "average_confidence": 0.0,
            "uptime_start": datetime.now()
        }
        self.performance_history = []
    
    def record_batch_result(self, result: PipelineResult):
        """Record batch processing result"""
        self.metrics["total_batches"] += 1
        self.metrics["total_summaries"] += result.successful_items
        self.metrics["total_errors"] += result.failed_items
        
        # Update averages
        total_summaries = self.metrics["total_summaries"]
        if total_summaries > 0:
            current_avg_time = self.metrics["average_processing_time"]
            current_avg_conf = self.metrics["average_confidence"]
            
            # Weighted averages
            self.metrics["average_processing_time"] = (
                (current_avg_time * (total_summaries - result.successful_items) + 
                 result.processing_time * result.successful_items) / total_summaries
            )
            
            self.metrics["average_confidence"] = (
                (current_avg_conf * (total_summaries - result.successful_items) + 
                 result.average_confidence * result.successful_items) / total_summaries
            )
        
        # Store performance history
        self.performance_history.append({
            "timestamp": datetime.now().isoformat(),
            "batch_id": result.batch_id,
            "processing_time": result.processing_time,
            "confidence": result.average_confidence,
            "success_rate": result.successful_items / result.total_items if result.total_items > 0 else 0
        })
        
        # Keep last 100 entries
        if len(self.performance_history) > 100:
            self.performance_history = self.performance_history[-100:]
    
    def get_health_status(self) -> Dict[str, Any]:
        """Get current system health status"""
        uptime = datetime.now() - self.metrics["uptime_start"]
        
        # Create JSON-serializable metrics
        serializable_metrics = {
            "total_batches": self.metrics["total_batches"],
            "total_summaries": self.metrics["total_summaries"],
            "total_errors": self.metrics["total_errors"],
            "average_processing_time": self.metrics["average_processing_time"],
            "average_confidence": self.metrics["average_confidence"],
            "uptime_start": self.metrics["uptime_start"].isoformat()
        }
        
        return {
            "status": "healthy" if self.metrics["average_confidence"] > 0.8 else "degraded",
            "uptime_hours": uptime.total_seconds() / 3600,
            "metrics": serializable_metrics,
            "recent_performance": self.performance_history[-10:] if self.performance_history else []
        }

class BusinessDataValidator:
    """Validates business data before processing"""
    
    @staticmethod
    def validate_data_item(data: Dict[str, Any], data_type: BusinessDataType) -> tuple[bool, List[str]]:
        """Validate a single data item"""
        errors = []
        
        # Common validations
        if not isinstance(data, dict):
            errors.append("Data must be a dictionary")
            return False, errors
        
        # Type-specific validations
        if data_type == BusinessDataType.SALES_SUMMARY:
            required_fields = ["period", "total_revenue"]
            numeric_fields = ["total_revenue", "growth_rate"]
            
        elif data_type == BusinessDataType.FINANCIAL_SUMMARY:
            required_fields = ["period", "revenue"]
            numeric_fields = ["revenue", "expenses", "profit", "margin"]
            
        elif data_type == BusinessDataType.CUSTOMER_FEEDBACK:
            required_fields = ["period", "feedback_count"]
            numeric_fields = ["satisfaction_score", "nps_score"]
            
        else:
            required_fields = ["period"]
            numeric_fields = []
        
        # Check required fields
        for field in required_fields:
            if field not in data:
                errors.append(f"Missing required field: {field}")
        
        # Check numeric fields
        for field in numeric_fields:
            if field in data and not isinstance(data[field], (int, float)):
                errors.append(f"Field {field} must be numeric")
        
        return len(errors) == 0, errors

# Flyte Task Definitions (if available)
if FLYTE_AVAILABLE:
    
    @task(
        requests=Resources(cpu="1", mem="2Gi", gpu="1"),
        limits=Resources(cpu="2", mem="4Gi", gpu="1"),
        timeout=timedelta(seconds=300),
        retries=3
    )
    def process_business_data_batch(batch_data: dict) -> dict:
        """Flyte task for processing business data batch"""
        try:
            batch = BusinessDataBatch(**batch_data)
            pipeline = ProductionSummarizationPipeline()
            result = asyncio.run(pipeline.process_batch(batch))
            return asdict(result)
        except Exception as e:
            logger.error(f"Batch processing failed: {e}")
            raise
    
    @task(
        requests=Resources(cpu="0.5", mem="1Gi"),
        timeout=timedelta(seconds=60)
    )
    def validate_business_data(data_items: List[dict], data_type_str: str) -> dict:
        """Flyte task for data validation"""
        data_type = BusinessDataType(data_type_str)
        validator = BusinessDataValidator()
        
        validation_results = []
        for i, item in enumerate(data_items):
            is_valid, errors = validator.validate_data_item(item, data_type)
            validation_results.append({
                "index": i,
                "valid": is_valid,
                "errors": errors
            })
        
        return {
            "total_items": len(data_items),
            "valid_items": sum(1 for r in validation_results if r["valid"]),
            "validation_results": validation_results
        }
    
    @dynamic
    def dynamic_batch_processing(batches: List[dict]) -> List[dict]:
        """Dynamic Flyte workflow for parallel batch processing"""
        results = []
        for batch_data in batches:
            result = process_business_data_batch(batch_data=batch_data)
            results.append(result)
        return results
    
    @workflow
    def business_summarization_workflow(
        data_items: List[dict],
        data_type_str: str,
        style_str: str = "executive",
        batch_size: int = 10
    ) -> dict:
        """Main Flyte workflow for business summarization"""
        
        # Step 1: Validate data
        validation_result = validate_business_data(
            data_items=data_items,
            data_type_str=data_type_str
        )
        
        # Step 2: Create batches
        data_type = BusinessDataType(data_type_str)
        style = SummaryStyle(style_str)
        
        batches = []
        valid_items = [
            item for i, item in enumerate(data_items)
            if validation_result["validation_results"][i]["valid"]
        ]
        
        for i in range(0, len(valid_items), batch_size):
            batch_items = valid_items[i:i + batch_size]
            batch = BusinessDataBatch(
                batch_id=f"batch_{i//batch_size + 1}",
                data_items=batch_items,
                data_type=data_type,
                style=style,
                processing_timestamp=datetime.now(),
                source_system="flyte_workflow"
            )
            batches.append(asdict(batch))
        
        # Step 3: Process batches in parallel
        batch_results = dynamic_batch_processing(batches=batches)
        
        # Step 4: Aggregate results
        return {
            "validation_result": validation_result,
            "batch_results": batch_results,
            "total_batches": len(batches),
            "workflow_timestamp": datetime.now().isoformat()
        }

class ProductionSummarizationPipeline:
    """Production-ready business summarization pipeline"""
    
    def __init__(self, config: PipelineConfig = None):
        self.config = config or PipelineConfig()
        self.summarizer = ContextEnhancedSummarizer()
        self.monitor = ProductionMonitor()
        self.validator = BusinessDataValidator()
        
        # Create output directory
        Path(self.config.output_directory).mkdir(exist_ok=True)
        
        logger.info(f"✅ Production pipeline initialized")
        logger.info(f"📁 Output directory: {self.config.output_directory}")
        logger.info(f"⚙️  Config: {self.config}")
    
    async def process_batch(self, batch: BusinessDataBatch) -> PipelineResult:
        """Process a batch of business data"""
        start_time = time.time()
        
        logger.info(f"🎯 Processing batch {batch.batch_id} ({len(batch.data_items)} items)")
        
        summaries = []
        errors = []
        
        for i, data_item in enumerate(batch.data_items):
            try:
                # Validate data item
                is_valid, validation_errors = self.validator.validate_data_item(
                    data_item, batch.data_type
                )
                
                if not is_valid:
                    errors.append({
                        "item_index": i,
                        "error_type": "validation",
                        "errors": validation_errors
                    })
                    continue
                
                # Generate enhanced summary
                result = await self.summarizer.generate_enhanced_summary(
                    business_data=data_item,
                    data_type=batch.data_type,
                    style=batch.style,
                    include_context=True
                )
                
                # Quality check
                if result.confidence_score < self.config.quality_threshold:
                    errors.append({
                        "item_index": i,
                        "error_type": "quality",
                        "confidence": result.confidence_score,
                        "threshold": self.config.quality_threshold
                    })
                    continue
                
                summaries.append(result)
                
            except Exception as e:
                errors.append({
                    "item_index": i,
                    "error_type": "processing",
                    "error": str(e)
                })
                logger.error(f"❌ Item {i} processing failed: {e}")
        
        # Calculate results
        processing_time = time.time() - start_time
        average_confidence = (
            sum(s.confidence_score for s in summaries) / len(summaries)
            if summaries else 0.0
        )
        
        result = PipelineResult(
            batch_id=batch.batch_id,
            total_items=len(batch.data_items),
            successful_items=len(summaries),
            failed_items=len(errors),
            processing_time=processing_time,
            average_confidence=average_confidence,
            summaries=summaries,
            errors=errors,
            metadata={
                "data_type": batch.data_type.value,
                "style": batch.style.value,
                "source_system": batch.source_system,
                "processing_timestamp": batch.processing_timestamp.isoformat()
            }
        )
        
        # Record metrics
        self.monitor.record_batch_result(result)
        
        # Save results
        await self._save_batch_results(result)
        
        logger.info(f"✅ Batch {batch.batch_id} completed: {result.successful_items}/{result.total_items} successful in {processing_time:.2f}s")
        
        return result
    
    async def _save_batch_results(self, result: PipelineResult):
        """Save batch results to disk"""
        output_file = Path(self.config.output_directory) / f"{result.batch_id}_results.json"
        
        # Prepare serializable data
        serializable_result = {
            "batch_id": result.batch_id,
            "total_items": result.total_items,
            "successful_items": result.successful_items,
            "failed_items": result.failed_items,
            "processing_time": result.processing_time,
            "average_confidence": result.average_confidence,
            "summaries": [
                {
                    "summary": s.summary,
                    "confidence_score": s.confidence_score,
                    "processing_time": s.processing_time,
                    "historical_insights": s.historical_insights,
                    "recommendations": s.recommendations,
                    "context_sources": s.context_sources
                }
                for s in result.summaries
            ],
            "errors": result.errors,
            "metadata": result.metadata
        }
        
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(serializable_result, f, indent=2, ensure_ascii=False)
        
        logger.info(f"💾 Results saved to: {output_file}")
    
    def get_system_health(self) -> Dict[str, Any]:
        """Get current system health and metrics"""
        return self.monitor.get_health_status()
    
    def cleanup(self):
        """Clean up pipeline resources"""
        self.summarizer.cleanup()

async def test_production_pipeline():
    """Test production pipeline with realistic data"""
    print("🏭 Testing NAJA Phase 4.4: Production Pipeline")
    print("=" * 60)
    
    # Initialize production pipeline
    config = PipelineConfig(
        max_workers=2,
        batch_size=3,
        quality_threshold=0.85,
        output_directory="test_production_summaries"
    )
    
    pipeline = ProductionSummarizationPipeline(config)
    
    # Create test batches
    test_batches = [
        BusinessDataBatch(
            batch_id="sales_q1_2025",
            data_items=[
                {
                    "period": "Janeiro 2025",
                    "total_revenue": 1100000.50,
                    "growth_rate": 15.2,
                    "new_customers": 89,
                    "customer_retention": 92.5,
                    "transaction_count": 1945,
                    "avg_deal_size": 565.30
                },
                {
                    "period": "Fevereiro 2025",
                    "total_revenue": 1245000.75,
                    "growth_rate": 18.8,
                    "new_customers": 124,
                    "customer_retention": 94.1,
                    "transaction_count": 2201,
                    "avg_deal_size": 565.67
                },
                {
                    "period": "Março 2025",
                    "total_revenue": 1390000.25,
                    "growth_rate": 22.1,
                    "new_customers": 156,
                    "customer_retention": 95.3,
                    "transaction_count": 2467,
                    "avg_deal_size": 563.42
                }
            ],
            data_type=BusinessDataType.SALES_SUMMARY,
            style=SummaryStyle.EXECUTIVE,
            processing_timestamp=datetime.now(),
            source_system="production_test",
            priority=1
        ),
        BusinessDataBatch(
            batch_id="finance_q1_2025",
            data_items=[
                {
                    "period": "Q1 2025",
                    "revenue": 3735000.50,
                    "expenses": 2801250.75,
                    "profit": 933749.75,
                    "margin": 25.0,
                    "cash_flow": 567000.25,
                    "operating_expenses": 1890000,
                    "marketing_spend": 345000
                },
                {
                    "period": "Q1 2024 (comparativo)",
                    "revenue": 3100000.00,
                    "expenses": 2480000.00,
                    "profit": 620000.00,
                    "margin": 20.0,
                    "cash_flow": 415000.00,
                    "operating_expenses": 1680000,
                    "marketing_spend": 290000
                }
            ],
            data_type=BusinessDataType.FINANCIAL_SUMMARY,
            style=SummaryStyle.TECHNICAL,
            processing_timestamp=datetime.now(),
            source_system="production_test"
        )
    ]
    
    # Process batches
    results = []
    total_start_time = time.time()
    
    for batch in test_batches:
        print(f"\n📦 Processing batch: {batch.batch_id}")
        print(f"   Data type: {batch.data_type.value}")
        print(f"   Items: {len(batch.data_items)}")
        print(f"   Style: {batch.style.value}")
        
        result = await pipeline.process_batch(batch)
        results.append(result)
        
        print(f"✅ Batch Results:")
        print(f"   Success rate: {result.successful_items}/{result.total_items} ({result.successful_items/result.total_items*100:.1f}%)")
        print(f"   Average confidence: {result.average_confidence:.3f}")
        print(f"   Processing time: {result.processing_time:.2f}s")
        print(f"   Errors: {result.failed_items}")
        
        if result.errors:
            print(f"❌ Errors found:")
            for error in result.errors:
                print(f"   • Item {error['item_index']}: {error['error_type']}")
    
    total_processing_time = time.time() - total_start_time
    
    # System health check
    print(f"\n🏥 System Health Status:")
    health = pipeline.get_system_health()
    print(f"   Status: {health['status']}")
    print(f"   Total batches: {health['metrics']['total_batches']}")
    print(f"   Total summaries: {health['metrics']['total_summaries']}")
    print(f"   Average confidence: {health['metrics']['average_confidence']:.3f}")
    print(f"   Average processing time: {health['metrics']['average_processing_time']:.2f}s")
    
    # Performance summary
    total_items = sum(r.total_items for r in results)
    total_successful = sum(r.successful_items for r in results)
    overall_confidence = sum(r.average_confidence * r.successful_items for r in results) / total_successful if total_successful > 0 else 0
    
    print(f"\n📊 Performance Summary:")
    print(f"   Total processing time: {total_processing_time:.2f}s")
    print(f"   Total items processed: {total_items}")
    print(f"   Overall success rate: {total_successful}/{total_items} ({total_successful/total_items*100:.1f}%)")
    print(f"   Overall confidence: {overall_confidence:.3f}")
    print(f"   Throughput: {total_successful/total_processing_time:.1f} summaries/second")
    
    # Save comprehensive results
    # Convert config to dict manually to avoid datetime issues
    config_dict = {
        "max_workers": config.max_workers,
        "timeout_seconds": config.timeout_seconds,
        "retry_attempts": config.retry_attempts,
        "batch_size": config.batch_size,
        "enable_monitoring": config.enable_monitoring,
        "output_directory": config.output_directory,
        "quality_threshold": config.quality_threshold
    }
    
    comprehensive_results = {
        "test_timestamp": datetime.now().isoformat(),
        "phase": "4.4 - Production Pipeline",
        "configuration": config_dict,
        "total_processing_time": total_processing_time,
        "batch_results": [
            {
                "batch_id": r.batch_id,
                "total_items": r.total_items,
                "successful_items": r.successful_items,
                "processing_time": r.processing_time,
                "average_confidence": r.average_confidence,
                "errors": r.errors
            }
            for r in results
        ],
        "system_health": health,
        "performance_metrics": {
            "total_items": total_items,
            "total_successful": total_successful,
            "overall_confidence": overall_confidence,
            "throughput_per_second": total_successful/total_processing_time
        }
    }
    
    with open("production_pipeline_results.json", "w", encoding="utf-8") as f:
        json.dump(comprehensive_results, f, indent=2, ensure_ascii=False)
    
    print(f"\n💾 Comprehensive results saved to: production_pipeline_results.json")
    print(f"✅ Phase 4.4 Production Pipeline Test Complete!")
    
    if FLYTE_AVAILABLE:
        print(f"🚀 Flyte workflows available for production deployment")
    else:
        print(f"⚠️  Install Flyte for full production capabilities: pip install flytekit")
    
    print(f"🎯 Phase 4 LLM Summarization COMPLETE!")
    print(f"🏆 Ready for integration with MCP services and production deployment")
    
    # Cleanup
    pipeline.cleanup()

if __name__ == "__main__":
    asyncio.run(test_production_pipeline())
