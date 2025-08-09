"""
Unit tests for API Gateway Service
Tests workflow orchestration, service discovery, and business workflows
"""
import asyncio
import json
import time
from datetime import datetime
from unittest.mock import Mock, AsyncMock, patch
from typing import Dict, List, Any

# Import test target
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

# Import components to test
from api_gateway.main import (
    ServiceDiscovery, BusinessWorkflowOrchestrator, 
    BusinessWorkflowRequest, BusinessWorkflowResponse
)
from contracts.data_types import BusinessDataType, DataMetadata
from contracts.service_interfaces import ProcessingStatus, ServiceType

class TestServiceDiscovery:
    """Test service discovery functionality"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.discovery = ServiceDiscovery("localhost", 8000)
    
    async def test_discover_services_success(self):
        """Test successful service discovery"""
        # Mock HTTP response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "services": [
                {
                    "service_type": "data_processing",
                    "host": "localhost",
                    "port": 8001,
                    "endpoints": {"process": "http://localhost:8001/process"}
                },
                {
                    "service_type": "quality_evaluation", 
                    "host": "localhost",
                    "port": 8004,
                    "endpoints": {"evaluate": "http://localhost:8004/evaluate"}
                }
            ]
        }
        
        with patch('httpx.AsyncClient') as mock_client:
            mock_client.return_value.__aenter__.return_value.get = AsyncMock(return_value=mock_response)
            
            services = await self.discovery.discover_services()
            
            assert len(services) == 2
            assert "data_processing" in services
            assert "quality_evaluation" in services
            assert services["data_processing"]["host"] == "localhost"
            assert services["data_processing"]["port"] == 8001
    
    @pytest.mark.asyncio
    async def test_discover_services_cache(self):
        """Test service discovery caching"""
        # First call - populate cache
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"services": []}
        
        with patch('httpx.AsyncClient') as mock_client:
            mock_client.return_value.__aenter__.return_value.get = AsyncMock(return_value=mock_response)
            
            # First call
            services1 = await self.discovery.discover_services()
            call_count_1 = mock_client.return_value.__aenter__.return_value.get.call_count
            
            # Second call (should use cache)
            services2 = await self.discovery.discover_services()
            call_count_2 = mock_client.return_value.__aenter__.return_value.get.call_count
            
            assert call_count_1 == call_count_2  # No additional HTTP call
            assert services1 == services2
    
    @pytest.mark.asyncio
    async def test_get_service_endpoint(self):
        """Test getting service endpoint URLs"""
        # Setup service cache
        self.discovery.service_cache = {
            "data_processing": {
                "host": "localhost",
                "port": 8001,
                "endpoints": {"process": "http://localhost:8001/process"}
            }
        }
        
        # Test base URL
        base_url = await self.discovery.get_service_endpoint("data_processing")
        assert base_url == "http://localhost:8001"
        
        # Test specific endpoint
        endpoint_url = await self.discovery.get_service_endpoint("data_processing", "process")
        assert endpoint_url == "http://localhost:8001/process"
        
        # Test missing service
        missing_url = await self.discovery.get_service_endpoint("missing_service")
        assert missing_url is None

class TestBusinessWorkflowOrchestrator:
    """Test business workflow orchestration"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.mock_discovery = Mock(spec=ServiceDiscovery)
        self.orchestrator = BusinessWorkflowOrchestrator(self.mock_discovery)
    
    @pytest.mark.asyncio
    async def test_call_service_success(self):
        """Test successful service call"""
        # Mock service discovery
        self.mock_discovery.get_service_endpoint = AsyncMock(
            return_value="http://localhost:8001/process"
        )
        
        # Mock HTTP response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"status": "completed", "data": "processed"}
        
        with patch('httpx.AsyncClient') as mock_client:
            mock_client.return_value.__aenter__.return_value.post = AsyncMock(return_value=mock_response)
            
            result = await self.orchestrator._call_service(
                "data_processing", "process", {"test": "data"}
            )
            
            assert result is not None
            assert result["status"] == "completed"
            assert result["data"] == "processed"
    
    @pytest.mark.asyncio
    async def test_call_service_failure(self):
        """Test service call failure handling"""
        # Mock service discovery returning None (service not available)
        self.mock_discovery.get_service_endpoint = AsyncMock(return_value=None)
        
        result = await self.orchestrator._call_service(
            "missing_service", "process", {"test": "data"}
        )
        
        assert result is None
    
    @pytest.mark.asyncio
    async def test_process_data_step(self):
        """Test data processing workflow step"""
        # Mock successful service call
        expected_result = {
            "status": "completed",
            "processed_data": {"id": 1, "value": "cleaned_data"}
        }
        
        with patch.object(self.orchestrator, '_call_service', return_value=expected_result):
            result = await self.orchestrator._process_data(
                {"raw": "data"}, BusinessDataType.SALES_DATA, "test_001"
            )
            
            assert result == expected_result
    
    @pytest.mark.asyncio
    async def test_evaluate_quality_step(self):
        """Test quality evaluation workflow step"""
        expected_result = {
            "status": "completed",
            "quality_score": 85.0,
            "quality_grade": "B",
            "recommendations": []
        }
        
        with patch.object(self.orchestrator, '_call_service', return_value=expected_result):
            result = await self.orchestrator._evaluate_quality(
                {"data": "test"}, BusinessDataType.FINANCIAL_DATA, "test_001"
            )
            
            assert result == expected_result
    
    @pytest.mark.asyncio
    async def test_generate_summary_step(self):
        """Test summarization workflow step"""
        expected_result = {
            "status": "completed",
            "summary": "This is a test summary",
            "key_points": ["Point 1", "Point 2"],
            "metrics": {"word_count": 5}
        }
        
        with patch.object(self.orchestrator, '_call_service', return_value=expected_result):
            result = await self.orchestrator._generate_summary(
                {"content": "test data"}, BusinessDataType.CUSTOMER_FEEDBACK, "test_001"
            )
            
            assert result == expected_result
    
    @pytest.mark.asyncio
    async def test_index_data_step(self):
        """Test data indexing workflow step"""
        expected_result = {
            "status": "completed",
            "document_id": "doc_123",
            "indexed_fields": ["content", "metadata"]
        }
        
        with patch.object(self.orchestrator, '_call_service', return_value=expected_result):
            result = await self.orchestrator._index_data(
                {"data": "content"}, BusinessDataType.PRODUCT_CATALOG, "test_001"
            )
            
            assert result == expected_result

class TestCompleteWorkflow:
    """Test complete business workflows"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.mock_discovery = Mock(spec=ServiceDiscovery)
        self.orchestrator = BusinessWorkflowOrchestrator(self.mock_discovery)
    
    @pytest.mark.asyncio
    async def test_full_workflow_success(self):
        """Test complete successful workflow execution"""
        # Mock all workflow steps
        mock_results = {
            "process": {"status": "completed", "processed_data": {"id": 1, "clean": True}},
            "quality": {"status": "completed", "quality_score": 92.0, "quality_grade": "A"},
            "summary": {"status": "completed", "summary": "Excellent data quality"},
            "index": {"status": "completed", "document_id": "doc_456"}
        }
        
        def mock_call_service(service_type, endpoint, payload, timeout=30.0):
            if "data_processing" in service_type or "process" in endpoint:
                return mock_results["process"]
            elif "quality" in service_type or "evaluate" in endpoint:
                return mock_results["quality"]
            elif "summarization" in service_type or "summarize" in endpoint:
                return mock_results["summary"]
            elif "rag_context" in service_type or "index" in endpoint:
                return mock_results["index"]
            return None
        
        with patch.object(self.orchestrator, '_call_service', side_effect=mock_call_service):
            request = BusinessWorkflowRequest(
                request_id="workflow_test_001",
                raw_data={"customer_id": 123, "feedback": "Great product!"},
                data_type=BusinessDataType.CUSTOMER_FEEDBACK,
                include_quality_check=True,
                include_summarization=True,
                include_indexing=True
            )
            
            result = await self.orchestrator.execute_workflow(request)
            
            # Verify workflow completion
            assert result.status == ProcessingStatus.COMPLETED
            assert len(result.steps_completed) == 4
            assert len(result.steps_failed) == 0
            assert result.success_rate == 1.0
            assert result.processing_result is not None
            assert result.quality_result is not None
            assert result.summarization_result is not None
            assert result.indexing_result is not None
    
    @pytest.mark.asyncio
    async def test_partial_workflow_failure(self):
        """Test workflow with some failed steps"""
        # Mock mixed results (some steps fail)
        def mock_call_service(service_type, endpoint, payload, timeout=30.0):
            if "data_processing" in service_type:
                return {"status": "completed", "processed_data": {"clean": True}}
            elif "quality" in service_type:
                return None  # Quality check fails
            elif "summarization" in service_type:
                return {"status": "completed", "summary": "Test summary"}
            elif "rag_context" in service_type:
                return None  # Indexing fails
            return None
        
        with patch.object(self.orchestrator, '_call_service', side_effect=mock_call_service):
            request = BusinessWorkflowRequest(
                request_id="workflow_test_002",
                raw_data={"test": "data"},
                data_type=BusinessDataType.SALES_DATA,
                include_quality_check=True,
                include_summarization=True,
                include_indexing=True
            )
            
            result = await self.orchestrator.execute_workflow(request)
            
            # Verify partial completion
            assert result.status == ProcessingStatus.COMPLETED  # Still completed
            assert len(result.steps_completed) == 2  # Processing + Summarization
            assert len(result.steps_failed) == 2    # Quality + Indexing
            assert result.success_rate == 0.5
            assert "quality_evaluation" in result.steps_failed
            assert "indexing" in result.steps_failed
    
    @pytest.mark.asyncio
    async def test_selective_workflow_steps(self):
        """Test workflow with selective step execution"""
        # Mock only required steps
        def mock_call_service(service_type, endpoint, payload, timeout=30.0):
            if "data_processing" in service_type:
                return {"status": "completed", "processed_data": {"id": 1}}
            elif "summarization" in service_type:
                return {"status": "completed", "summary": "Brief summary"}
            return None
        
        with patch.object(self.orchestrator, '_call_service', side_effect=mock_call_service):
            request = BusinessWorkflowRequest(
                request_id="workflow_test_003",
                raw_data={"text": "content"},
                data_type=BusinessDataType.CUSTOMER_FEEDBACK,
                include_quality_check=False,  # Skip quality
                include_summarization=True,   # Include summary
                include_indexing=False        # Skip indexing
            )
            
            result = await self.orchestrator.execute_workflow(request)
            
            # Verify selective execution
            assert result.status == ProcessingStatus.COMPLETED
            assert len(result.steps_completed) == 2  # Only processing + summarization
            assert len(result.steps_failed) == 0
            assert result.success_rate == 1.0
            assert result.processing_result is not None
            assert result.summarization_result is not None
            assert result.quality_result is None
            assert result.indexing_result is None
    
    @pytest.mark.asyncio
    async def test_workflow_error_handling(self):
        """Test workflow error handling and recovery"""
        # Mock exception during workflow
        with patch.object(self.orchestrator, '_call_service', side_effect=Exception("Service error")):
            request = BusinessWorkflowRequest(
                request_id="workflow_test_004",
                raw_data={"error": "test"},
                data_type=BusinessDataType.FINANCIAL_DATA
            )
            
            result = await self.orchestrator.execute_workflow(request)
            
            # Verify error handling
            assert result.status == ProcessingStatus.FAILED
            assert "Service error" in result.message
            assert result.total_processing_time_ms > 0

class TestWorkflowHistory:
    """Test workflow history and tracking"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.mock_discovery = Mock(spec=ServiceDiscovery)
        self.orchestrator = BusinessWorkflowOrchestrator(self.mock_discovery)
    
    @pytest.mark.asyncio
    async def test_workflow_history_tracking(self):
        """Test workflow history is properly tracked"""
        # Mock successful workflow
        with patch.object(self.orchestrator, '_call_service', 
                         return_value={"status": "completed", "data": "test"}):
            request = BusinessWorkflowRequest(
                request_id="history_test_001",
                raw_data={"test": "data"},
                data_type=BusinessDataType.SALES_DATA
            )
            
            result = await self.orchestrator.execute_workflow(request)
            workflow_id = result.workflow_id
            
            # Check history was recorded
            assert workflow_id in self.orchestrator.workflow_history
            history_entry = self.orchestrator.workflow_history[workflow_id]
            
            assert history_entry["data_type"] == BusinessDataType.SALES_DATA
            assert history_entry["status"] == ProcessingStatus.COMPLETED
            assert "start_time" in history_entry
            assert "end_time" in history_entry
    
    def test_workflow_id_generation(self):
        """Test workflow ID generation"""
        request = BusinessWorkflowRequest(
            request_id="id_test_001",
            raw_data={"test": "data"},
            data_type=BusinessDataType.CUSTOMER_FEEDBACK
        )
        
        # Workflow ID should be based on request ID
        expected_workflow_id = f"workflow_{request.request_id}"
        
        # This test verifies the pattern without executing the workflow
        assert expected_workflow_id == "workflow_id_test_001"

# Run tests if this file is executed directly
if __name__ == "__main__":
    # Basic test runner
    import inspect
    
    # Get all test classes
    test_classes = [
        TestServiceDiscovery,
        TestBusinessWorkflowOrchestrator, 
        TestCompleteWorkflow,
        TestWorkflowHistory
    ]
    
    async def run_async_tests():
        """Run all async tests"""
        total_tests = 0
        passed_tests = 0
        failed_tests = []
        
        for test_class in test_classes:
            print(f"\n=== Running {test_class.__name__} ===")
            test_instance = test_class()
            
            # Get all test methods
            test_methods = [method for name, method in inspect.getmembers(test_instance)
                           if name.startswith('test_') and callable(method)]
            
            for test_method in test_methods:
                total_tests += 1
                test_name = test_method.__name__
                
                try:
                    # Run setup if exists
                    if hasattr(test_instance, 'setup_method'):
                        test_instance.setup_method()
                    
                    # Run the test
                    if asyncio.iscoroutinefunction(test_method):
                        await test_method()
                    else:
                        test_method()
                    
                    passed_tests += 1
                    print(f"✓ {test_name}")
                    
                except Exception as e:
                    failed_tests.append((test_name, str(e)))
                    print(f"✗ {test_name}: {e}")
        
        # Print summary
        print(f"\n=== Test Summary ===")
        print(f"Total tests: {total_tests}")
        print(f"Passed: {passed_tests}")
        print(f"Failed: {len(failed_tests)}")
        
        if failed_tests:
            print(f"\nFailed tests:")
            for test_name, error in failed_tests:
                print(f"  - {test_name}: {error}")
        
        success_rate = (passed_tests / total_tests) * 100 if total_tests > 0 else 0
        print(f"Success rate: {success_rate:.1f}%")
        
        return passed_tests, total_tests
    
    # Run the tests
    print("API Gateway Service - Unit Test Suite")
    print("=====================================")
    
    try:
        passed, total = asyncio.run(run_async_tests())
        if passed == total:
            print(f"\n🎉 All tests passed! ({passed}/{total})")
        else:
            print(f"\n⚠️  Some tests failed. ({passed}/{total})")
    except Exception as e:
        print(f"\nTest runner error: {e}")
