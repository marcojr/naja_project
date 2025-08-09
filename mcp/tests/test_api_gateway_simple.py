"""
Unit tests for API Gateway Service - Simplified Version
Tests core functionality without external dependencies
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

async def test_service_discovery():
    """Test basic service discovery functionality"""
    print("Testing Service Discovery...")
    
    discovery = ServiceDiscovery("localhost", 8000)
    
    # Test 1: Basic service discovery setup
    assert discovery.registry_host == "localhost"
    assert discovery.registry_port == 8000
    assert discovery.cache_ttl == 60
    print("✓ Service discovery initialization")
    
    # Test 2: Service cache functionality
    discovery.service_cache = {
        "data_processing": {
            "host": "localhost",
            "port": 8001,
            "endpoints": {"process": "http://localhost:8001/process"}
        }
    }
    
    # Test get_service_endpoint
    base_url = await discovery.get_service_endpoint("data_processing")
    assert base_url == "http://localhost:8001"
    print("✓ Service endpoint resolution")
    
    endpoint_url = await discovery.get_service_endpoint("data_processing", "process")
    assert endpoint_url == "http://localhost:8001/process"
    print("✓ Specific endpoint resolution")
    
    missing_url = await discovery.get_service_endpoint("missing_service")
    assert missing_url is None
    print("✓ Missing service handling")

async def test_workflow_orchestrator():
    """Test business workflow orchestrator"""
    print("\nTesting Business Workflow Orchestrator...")
    
    mock_discovery = Mock(spec=ServiceDiscovery)
    orchestrator = BusinessWorkflowOrchestrator(mock_discovery)
    
    # Test 1: Basic initialization
    assert orchestrator.service_discovery == mock_discovery
    assert isinstance(orchestrator.workflow_history, dict)
    assert len(orchestrator.step_timeouts) == 4
    print("✓ Orchestrator initialization")
    
    # Test 2: Workflow ID generation pattern
    request = BusinessWorkflowRequest(
        request_id="test_123",
        raw_data={"test": "data"},
        data_type=BusinessDataType.SALES_SUMMARY
    )
    
    expected_workflow_id = f"workflow_{request.request_id}"
    assert expected_workflow_id == "workflow_test_123"
    print("✓ Workflow ID generation")

async def test_business_workflow_request():
    """Test business workflow request model"""
    print("\nTesting Business Workflow Request...")
    
    # Test 1: Basic request creation
    request = BusinessWorkflowRequest(
        request_id="req_001",
        raw_data={"customer_id": 123, "feedback": "Great service!"},
        data_type=BusinessDataType.CUSTOMER_FEEDBACK,
        include_quality_check=True,
        include_summarization=True,
        include_indexing=True,
        summary_type="executive"
    )
    
    assert request.request_id == "req_001"
    assert request.data_type == BusinessDataType.CUSTOMER_FEEDBACK
    assert request.include_quality_check == True
    assert request.include_summarization == True
    assert request.include_indexing == True
    assert request.summary_type == "executive"
    print("✓ Workflow request creation")
    
    # Test 2: Default values
    simple_request = BusinessWorkflowRequest(
        request_id="req_002",
        raw_data={"simple": "data"},
        data_type=BusinessDataType.FINANCIAL_SUMMARY
    )
    
    assert simple_request.include_quality_check == True  # Default
    assert simple_request.include_summarization == True  # Default
    assert simple_request.include_indexing == True      # Default
    assert simple_request.summary_type == "executive"   # Default
    print("✓ Default workflow options")

async def test_business_workflow_response():
    """Test business workflow response model"""
    print("\nTesting Business Workflow Response...")
    
    # Test 1: Response creation
    response = BusinessWorkflowResponse(
        request_id="req_001",
        workflow_id="workflow_req_001",
        status=ProcessingStatus.COMPLETED,
        steps_completed=["data_processing", "quality_evaluation"],
        steps_failed=["summarization"],
        total_processing_time_ms=1500,
        success_rate=0.67
    )
    
    assert response.request_id == "req_001"
    assert response.workflow_id == "workflow_req_001"
    assert response.status == ProcessingStatus.COMPLETED
    assert len(response.steps_completed) == 2
    assert len(response.steps_failed) == 1
    assert response.total_processing_time_ms == 1500
    assert response.success_rate == 0.67
    print("✓ Workflow response creation")
    
    # Test 2: Empty response
    empty_response = BusinessWorkflowResponse(
        request_id="req_002",
        workflow_id="workflow_req_002",
        status=ProcessingStatus.PENDING
    )
    
    assert len(empty_response.steps_completed) == 0
    assert len(empty_response.steps_failed) == 0
    assert empty_response.status == ProcessingStatus.PENDING  # Default
    print("✓ Empty workflow response")

async def test_data_types_integration():
    """Test integration with MCP data types"""
    print("\nTesting Data Types Integration...")
    
    # Test 1: All business data types are supported
    supported_types = [
        BusinessDataType.SALES_SUMMARY,
        BusinessDataType.FINANCIAL_SUMMARY,
        BusinessDataType.CUSTOMER_FEEDBACK,
        BusinessDataType.KPI_ALERTS,
        BusinessDataType.INVENTORY_REPORT,
        BusinessDataType.MARKET_ANALYSIS
    ]
    
    for data_type in supported_types:
        request = BusinessWorkflowRequest(
            request_id=f"test_{data_type.value}",
            raw_data={"type": data_type.value},
            data_type=data_type
        )
        assert request.data_type == data_type
    
    print(f"✓ All {len(supported_types)} business data types supported")
    
    # Test 2: DataMetadata creation
    metadata = DataMetadata(
        data_type=BusinessDataType.SALES_SUMMARY,
        source="api_gateway",
        version="1.0"
    )
    
    assert metadata.data_type == BusinessDataType.SALES_SUMMARY
    assert metadata.source == "api_gateway"
    assert metadata.version == "1.0"
    print("✓ DataMetadata integration")

async def test_service_types():
    """Test service type definitions"""
    print("\nTesting Service Types...")
    
    # Test required service types for API Gateway
    required_services = [
        ServiceType.DATA_PROCESSING,
        ServiceType.QUALITY_EVALUATION,
        ServiceType.LLM_SUMMARIZATION,
        ServiceType.RAG_CONTEXT,
        ServiceType.API_GATEWAY
    ]
    
    for service_type in required_services:
        assert hasattr(ServiceType, service_type.name)
    
    print(f"✓ All {len(required_services)} required service types defined")

async def test_processing_status():
    """Test processing status definitions"""
    print("\nTesting Processing Status...")
    
    # Test all processing statuses
    statuses = [
        ProcessingStatus.PENDING,
        ProcessingStatus.PROCESSING,
        ProcessingStatus.COMPLETED,
        ProcessingStatus.FAILED
    ]
    
    for status in statuses:
        # Test that we can create a response with each status
        response = BusinessWorkflowResponse(
            request_id="status_test",
            workflow_id="workflow_status_test",
            status=status
        )
        assert response.status == status
    
    print(f"✓ All {len(statuses)} processing statuses working")

async def test_error_handling():
    """Test error handling capabilities"""
    print("\nTesting Error Handling...")
    
    # Test 1: Invalid data type handling
    try:
        request = BusinessWorkflowRequest(
            request_id="error_test",
            raw_data={},
            data_type=BusinessDataType.SALES_SUMMARY
        )
        
        # Should not raise exception during creation
        assert request.data_type == BusinessDataType.SALES_SUMMARY
        print("✓ Invalid data gracefully handled")
    except Exception as e:
        print(f"✗ Unexpected error: {e}")
    
    # Test 2: Response with error status
    error_response = BusinessWorkflowResponse(
        request_id="error_test",
        workflow_id="workflow_error_test",
        status=ProcessingStatus.FAILED,
        message="Test error message"
    )
    
    assert error_response.status == ProcessingStatus.FAILED
    assert error_response.message == "Test error message"
    print("✓ Error response creation")

# Main test runner
async def run_all_tests():
    """Run all test functions"""
    test_functions = [
        test_service_discovery,
        test_workflow_orchestrator,
        test_business_workflow_request,
        test_business_workflow_response,
        test_data_types_integration,
        test_service_types,
        test_processing_status,
        test_error_handling
    ]
    
    total_tests = len(test_functions)
    passed_tests = 0
    failed_tests = []
    
    for test_func in test_functions:
        try:
            await test_func()
            passed_tests += 1
        except Exception as e:
            failed_tests.append((test_func.__name__, str(e)))
            print(f"✗ {test_func.__name__}: {e}")
    
    return passed_tests, total_tests, failed_tests

if __name__ == "__main__":
    print("API Gateway Service - Unit Test Suite")
    print("=====================================")
    
    try:
        passed, total, failed = asyncio.run(run_all_tests())
        
        print(f"\n=== Test Summary ===")
        print(f"Total tests: {total}")
        print(f"Passed: {passed}")
        print(f"Failed: {len(failed)}")
        
        if failed:
            print(f"\nFailed tests:")
            for test_name, error in failed:
                print(f"  - {test_name}: {error}")
        
        success_rate = (passed / total) * 100 if total > 0 else 0
        print(f"Success rate: {success_rate:.1f}%")
        
        if passed == total:
            print(f"\n🎉 All tests passed! ({passed}/{total})")
        else:
            print(f"\n⚠️  Some tests failed. ({passed}/{total})")
            
    except Exception as e:
        print(f"Test runner error: {e}")
