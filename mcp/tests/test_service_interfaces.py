"""
Test Service Interfaces
=======================

Tests for service_interfaces.py module to ensure:
- Request/Response models validate correctly
- Base patterns work as expected
- Service-specific interfaces function properly
- Type safety is maintained across all interfaces
"""

from datetime import datetime
from pydantic import ValidationError

try:
    from contracts.service_interfaces import (
        BaseRequest, BaseResponse, ProcessingStatus,
        ProcessDataRequest, ProcessDataResponse,
        SearchDataRequest, SearchDataResponse, SearchResult,
        SummarizeDataRequest, SummarizeDataResponse,
        EvaluateQualityRequest, EvaluateQualityResponse, QualityMetric,
        RegisterServiceRequest, ServiceInfo, ServiceStatus
    )
    from contracts.data_types import BusinessDataType, DataMetadata
except ImportError:
    # Fallback import for testing
    import sys
    sys.path.append('..')
    from contracts.service_interfaces import (
        BaseRequest, BaseResponse, ProcessingStatus,
        ProcessDataRequest, ProcessDataResponse,
        SearchDataRequest, SearchDataResponse, SearchResult,
        SummarizeDataRequest, SummarizeDataResponse,
        EvaluateQualityRequest, EvaluateQualityResponse, QualityMetric,
        RegisterServiceRequest, ServiceInfo, ServiceStatus
    )
    from contracts.data_types import BusinessDataType, DataMetadata


class TestBasePatterns:
    """Test base request/response patterns"""
    
    def test_base_request_creation(self):
        """Test BaseRequest model"""
        request = BaseRequest(
            request_id="test_123",
            source_service="test_service"
        )
        
        assert request.request_id == "test_123"
        assert request.source_service == "test_service"
        assert isinstance(request.timestamp, datetime)
    
    def test_base_response_creation(self):
        """Test BaseResponse model"""
        response = BaseResponse(
            request_id="test_123",
            status=ProcessingStatus.COMPLETED,
            message="Success",
            processing_time_ms=150
        )
        
        assert response.request_id == "test_123"
        assert response.status == ProcessingStatus.COMPLETED
        assert response.message == "Success"
        assert response.processing_time_ms == 150
        assert isinstance(response.timestamp, datetime)
    
    def test_processing_status_enum(self):
        """Test ProcessingStatus enum values"""
        statuses = [
            ProcessingStatus.PENDING,
            ProcessingStatus.PROCESSING,
            ProcessingStatus.COMPLETED,
            ProcessingStatus.FAILED,
            ProcessingStatus.SKIPPED
        ]
        
        assert len(statuses) == 5
        assert ProcessingStatus.COMPLETED == "completed"
        assert ProcessingStatus.FAILED == "failed"


class TestDataProcessorInterfaces:
    """Test Data Processor service interfaces"""
    
    def test_process_data_request(self):
        """Test ProcessDataRequest creation"""
        metadata = DataMetadata(
            source="test_system",
            data_type=BusinessDataType.SALES_SUMMARY
        )
        
        request = ProcessDataRequest(
            request_id="proc_001",
            metadata=metadata,
            content={"total_sales": 15000.0, "period": "2024-Q1"},
            validation_rules={"min_sales": 1000.0},
            enrichment_options=["calculate_growth", "add_forecasts"]
        )
        
        assert request.request_id == "proc_001"
        assert request.metadata.data_type == BusinessDataType.SALES_SUMMARY
        assert request.content["total_sales"] == 15000.0
        assert "calculate_growth" in request.enrichment_options
    
    def test_process_data_response(self):
        """Test ProcessDataResponse creation"""
        response = ProcessDataResponse(
            request_id="proc_001",
            status=ProcessingStatus.COMPLETED,
            processed_data={"total_sales": 15000.0, "growth_rate": 5.2},
            validation_errors=None,
            enrichment_applied=["calculate_growth"],
            data_quality_score=0.95
        )
        
        assert response.status == ProcessingStatus.COMPLETED
        assert response.processed_data["growth_rate"] == 5.2
        assert response.data_quality_score == 0.95
        assert response.validation_errors is None
    
    def test_process_data_validation_errors(self):
        """Test validation error handling"""
        metadata = DataMetadata(
            source="test_system",
            data_type=BusinessDataType.SALES_SUMMARY
        )
        
        # Test missing required fields
        try:
            ProcessDataRequest(
                metadata=metadata,
                content={"sales": 15000.0}
                # Missing request_id
            )
            assert False, "Should have raised ValidationError"
        except ValidationError:
            pass  # Expected


class TestRAGContextInterfaces:
    """Test RAG Context service interfaces"""
    
    def test_search_data_request(self):
        """Test SearchDataRequest creation"""
        request = SearchDataRequest(
            request_id="search_001",
            query="sales performance Q1 2024",
            data_types=[BusinessDataType.SALES_SUMMARY, BusinessDataType.FINANCIAL_SUMMARY],
            limit=5,
            similarity_threshold=0.8,
            filters={"region": "North America"}
        )
        
        assert request.query == "sales performance Q1 2024"
        assert len(request.data_types) == 2
        assert request.limit == 5
        assert request.similarity_threshold == 0.8
        assert request.filters["region"] == "North America"
    
    def test_search_result_model(self):
        """Test SearchResult model"""
        metadata = DataMetadata(
            source="test_system",
            data_type=BusinessDataType.SALES_SUMMARY
        )
        
        result = SearchResult(
            document_id="doc_123",
            metadata=metadata,
            content={"total_sales": 20000.0},
            similarity_score=0.89,
            relevance_snippet="Q1 2024 sales reached $20,000..."
        )
        
        assert result.document_id == "doc_123"
        assert result.similarity_score == 0.89
        assert "Q1 2024" in result.relevance_snippet
    
    def test_search_data_response(self):
        """Test SearchDataResponse with multiple results"""
        metadata = DataMetadata(
            source="test_system",
            data_type=BusinessDataType.SALES_SUMMARY
        )
        
        results = [
            SearchResult(
                document_id="doc_1",
                metadata=metadata,
                content={"sales": 15000.0},
                similarity_score=0.92
            ),
            SearchResult(
                document_id="doc_2", 
                metadata=metadata,
                content={"sales": 18000.0},
                similarity_score=0.85
            )
        ]
        
        response = SearchDataResponse(
            request_id="search_001",
            status=ProcessingStatus.COMPLETED,
            results=results,
            total_matches=2
        )
        
        assert len(response.results) == 2
        assert response.results[0].similarity_score > response.results[1].similarity_score
        assert response.total_matches == 2


class TestLLMSummarizerInterfaces:
    """Test LLM Summarizer service interfaces"""
    
    def test_summarize_data_request(self):
        """Test SummarizeDataRequest creation"""
        data_items = [
            {"sales": 15000.0, "period": "2024-Q1"},
            {"sales": 18000.0, "period": "2024-Q2"}
        ]
        
        request = SummarizeDataRequest(
            request_id="summ_001",
            data_items=data_items,
            summary_type="executive",
            context="Quarterly board report",
            target_length=200,
            include_metrics=True
        )
        
        assert len(request.data_items) == 2
        assert request.summary_type == "executive"
        assert request.target_length == 200
        assert request.include_metrics == True
    
    def test_summarize_data_response(self):
        """Test SummarizeDataResponse creation"""
        response = SummarizeDataResponse(
            request_id="summ_001",
            status=ProcessingStatus.COMPLETED,
            summary="Sales increased from $15K to $18K showing 20% growth...",
            key_insights=["20% growth", "Strong Q2 performance"],
            confidence_score=0.88,
            token_usage={"input": 150, "output": 75}
        )
        
        assert "20% growth" in response.summary
        assert len(response.key_insights) == 2
        assert response.confidence_score == 0.88
        assert response.token_usage["input"] == 150


class TestQualityEvaluatorInterfaces:
    """Test Quality Evaluator service interfaces"""
    
    def test_quality_metric_model(self):
        """Test QualityMetric model"""
        metric = QualityMetric(
            metric_name="completeness",
            score=0.92,
            threshold=0.8,
            passed=True,
            details="All required fields present"
        )
        
        assert metric.metric_name == "completeness"
        assert metric.score == 0.92
        assert metric.passed == True
        assert "required fields" in metric.details
    
    def test_evaluate_quality_request(self):
        """Test EvaluateQualityRequest creation"""
        metadata = DataMetadata(
            source="test_system",
            data_type=BusinessDataType.SALES_SUMMARY
        )
        
        request = EvaluateQualityRequest(
            request_id="qual_001",
            data_item={"sales": 15000.0, "period": "2024-Q1"},
            metadata=metadata,
            quality_criteria=["completeness", "accuracy"],
            benchmark_data={"expected_sales_range": [10000, 20000]}
        )
        
        assert request.data_item["sales"] == 15000.0
        assert "completeness" in request.quality_criteria
        assert request.benchmark_data["expected_sales_range"][1] == 20000
    
    def test_evaluate_quality_response(self):
        """Test EvaluateQualityResponse with metrics"""
        metrics = [
            QualityMetric(
                metric_name="completeness",
                score=0.95,
                threshold=0.8,
                passed=True
            ),
            QualityMetric(
                metric_name="accuracy", 
                score=0.75,
                threshold=0.8,
                passed=False
            )
        ]
        
        response = EvaluateQualityResponse(
            request_id="qual_001",
            status=ProcessingStatus.COMPLETED,
            overall_score=0.85,
            metrics=metrics,
            recommendations=["Verify data sources", "Add validation rules"],
            data_classification="acceptable"
        )
        
        assert response.overall_score == 0.85
        assert len(response.metrics) == 2
        assert response.metrics[0].passed == True
        assert response.metrics[1].passed == False
        assert len(response.recommendations) == 2


class TestServiceRegistryInterfaces:
    """Test Service Registry interfaces"""
    
    def test_register_service_request(self):
        """Test RegisterServiceRequest creation"""
        request = RegisterServiceRequest(
            request_id="reg_001",
            service_name="data-processor",
            service_url="http://localhost:8001",
            service_type="data_processing",
            health_check_url="http://localhost:8001/health",
            metadata={"version": "1.0.0", "capabilities": ["validation", "enrichment"]}
        )
        
        assert request.service_name == "data-processor"
        assert request.service_url == "http://localhost:8001"
        assert request.metadata["version"] == "1.0.0"
    
    def test_service_info_model(self):
        """Test ServiceInfo model"""
        service_info = ServiceInfo(
            service_id="svc_123",
            service_name="data-processor",
            service_url="http://localhost:8001",
            service_type="data_processing",
            status=ServiceStatus.HEALTHY,
            last_heartbeat=datetime.now(),
            metadata={"version": "1.0.0"}
        )
        
        assert service_info.service_id == "svc_123"
        assert service_info.status == ServiceStatus.HEALTHY
        assert isinstance(service_info.last_heartbeat, datetime)


class TestCrossServiceIntegration:
    """Integration tests across multiple service interfaces"""
    
    def test_complete_workflow_simulation(self):
        """Test a complete workflow across multiple services"""
        
        # 1. Data arrives for processing
        metadata = DataMetadata(
            source="external_api",
            data_type=BusinessDataType.SALES_SUMMARY,
            correlation_id="workflow_001"
        )
        
        process_request = ProcessDataRequest(
            request_id="step_1",
            metadata=metadata,
            content={"total_sales": 15000.0, "period": "2024-Q1"}
        )
        
        # 2. Data gets processed successfully
        process_response = ProcessDataResponse(
            request_id="step_1",
            status=ProcessingStatus.COMPLETED,
            processed_data={"total_sales": 15000.0, "growth_rate": 5.2},
            data_quality_score=0.92
        )
        
        # 3. Data gets indexed for search
        # 4. Quality evaluation happens
        quality_request = EvaluateQualityRequest(
            request_id="step_4",
            data_item=process_response.processed_data,
            metadata=metadata
        )
        
        # 5. AI summarization
        summarize_request = SummarizeDataRequest(
            request_id="step_5",
            data_items=[process_response.processed_data],
            summary_type="brief"
        )
        
        # Verify the workflow chain
        assert process_request.metadata.correlation_id == "workflow_001"
        assert process_response.status == ProcessingStatus.COMPLETED
        assert quality_request.data_item == process_response.processed_data
        assert len(summarize_request.data_items) == 1
        
        # All requests should be serializable
        process_dict = process_request.model_dump()
        response_dict = process_response.model_dump()
        
        assert process_dict["request_id"] == "step_1"
        assert response_dict["status"] == "completed"


if __name__ == "__main__":
    print("Service interfaces tests would run here...")
    print("All test classes defined successfully!")
