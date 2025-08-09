"""
MCP System Integration Test - Quick Version
Tests basic integration without hanging imports
"""
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

def test_contracts_import():
    """Test that all contracts can be imported"""
    print("Testing Contracts Import...")
    
    try:
        from contracts.data_types import BusinessDataType, DataMetadata
        from contracts.service_interfaces import ProcessingStatus, ServiceType
        from contracts.settings import get_service_config
        print("✓ All contracts imported successfully")
        return True
    except Exception as e:
        print(f"✗ Contract import error: {e}")
        return False

def test_service_configs():
    """Test service configurations"""
    print("\nTesting Service Configurations...")
    
    try:
        from contracts.settings import get_service_config
        
        service_names = [
            "service_registry",
            "data_processor", 
            "rag_context",
            "llm_summarizer",
            "quality_evaluator",
            "api_gateway"
        ]
        
        configs = {}
        for service_name in service_names:
            config = get_service_config(service_name)
            configs[service_name] = config
            print(f"✓ {service_name} config loaded (port {config.port})")
        
        # Check port uniqueness
        ports = [config.port for config in configs.values()]
        if len(ports) == len(set(ports)):
            print("✓ All ports are unique")
        else:
            print("✗ Port conflicts detected")
            return False
            
        return True
        
    except Exception as e:
        print(f"✗ Service config error: {e}")
        return False

def test_data_types():
    """Test business data types"""
    print("\nTesting Business Data Types...")
    
    try:
        from contracts.data_types import BusinessDataType, DataMetadata
        
        # Test all business data types
        data_types = list(BusinessDataType)
        print(f"✓ {len(data_types)} business data types available:")
        
        for dt in data_types:
            print(f"  - {dt.value}")
            
            # Test metadata creation
            metadata = DataMetadata(
                data_type=dt,
                source="integration_test",
                version="1.0"
            )
            assert metadata.data_type == dt
        
        print("✓ All data types can create metadata")
        return True
        
    except Exception as e:
        print(f"✗ Data types error: {e}")
        return False

def test_service_types():
    """Test service type definitions"""
    print("\nTesting Service Types...")
    
    try:
        from contracts.service_interfaces import ServiceType
        
        required_services = [
            ServiceType.SERVICE_REGISTRY,
            ServiceType.DATA_PROCESSING,
            ServiceType.RAG_CONTEXT,
            ServiceType.LLM_SUMMARIZATION,
            ServiceType.QUALITY_EVALUATION,
            ServiceType.API_GATEWAY
        ]
        
        for service_type in required_services:
            print(f"✓ {service_type.value} service type defined")
        
        return True
        
    except Exception as e:
        print(f"✗ Service types error: {e}")
        return False

def test_processing_status():
    """Test processing status definitions"""
    print("\nTesting Processing Status...")
    
    try:
        from contracts.service_interfaces import ProcessingStatus
        
        statuses = [
            ProcessingStatus.PENDING,
            ProcessingStatus.PROCESSING,
            ProcessingStatus.COMPLETED,
            ProcessingStatus.FAILED
        ]
        
        for status in statuses:
            print(f"✓ {status.value} status available")
        
        return True
        
    except Exception as e:
        print(f"✗ Processing status error: {e}")
        return False

def test_basic_service_import():
    """Test basic service imports without instantiation"""
    print("\nTesting Basic Service Imports...")
    
    services_to_test = [
        ("service_registry.main", "ServiceRegistry"),
        ("data_processor.main", "DataProcessor"),
        ("rag_context.main", "DocumentStore"),
        ("llm_summarizer.main", "BusinessSummarizer"),
        ("quality_evaluator.main", "DataQualityEvaluator"),
        ("api_gateway.main", "BusinessWorkflowOrchestrator")
    ]
    
    imported_count = 0
    
    for module_name, class_name in services_to_test:
        try:
            module = __import__(module_name, fromlist=[class_name])
            service_class = getattr(module, class_name)
            print(f"✓ {class_name} imported successfully")
            imported_count += 1
        except Exception as e:
            print(f"✗ {class_name} import error: {e}")
    
    success_rate = (imported_count / len(services_to_test)) * 100
    print(f"✓ Service import success rate: {success_rate:.1f}% ({imported_count}/{len(services_to_test)})")
    
    return imported_count == len(services_to_test)

def test_sample_workflow_data():
    """Test sample workflow data creation"""
    print("\nTesting Sample Workflow Data...")
    
    try:
        from contracts.data_types import BusinessDataType
        from api_gateway.main import BusinessWorkflowRequest
        
        # Sample business data
        sample_data = {
            "customer_id": "CUST_001",
            "feedback": "Excellent service and product quality!",
            "rating": 5,
            "category": "service",
            "date": "2024-12-01"
        }
        
        # Create workflow request
        request = BusinessWorkflowRequest(
            request_id="integration_test_001",
            raw_data=sample_data,
            data_type=BusinessDataType.CUSTOMER_FEEDBACK,
            include_quality_check=True,
            include_summarization=True,
            include_indexing=True
        )
        
        print(f"✓ Workflow request created: {request.request_id}")
        print(f"✓ Data type: {request.data_type.value}")
        print(f"✓ Workflow options configured")
        
        return True
        
    except Exception as e:
        print(f"✗ Sample workflow error: {e}")
        return False

def run_quick_integration_tests():
    """Run all quick integration tests"""
    print("MCP System - Quick Integration Test")
    print("=" * 50)
    
    tests = [
        ("Contracts Import", test_contracts_import),
        ("Service Configurations", test_service_configs),
        ("Business Data Types", test_data_types),
        ("Service Types", test_service_types),
        ("Processing Status", test_processing_status),
        ("Basic Service Import", test_basic_service_import),
        ("Sample Workflow Data", test_sample_workflow_data)
    ]
    
    passed_tests = 0
    total_tests = len(tests)
    failed_tests = []
    
    for test_name, test_func in tests:
        try:
            success = test_func()
            if success:
                passed_tests += 1
            else:
                failed_tests.append(test_name)
        except Exception as e:
            print(f"✗ {test_name} failed with error: {e}")
            failed_tests.append(test_name)
    
    # Print summary
    print(f"\n" + "=" * 50)
    print(f"QUICK INTEGRATION TEST SUMMARY")
    print(f"=" * 50)
    print(f"Total tests: {total_tests}")
    print(f"Passed: {passed_tests}")
    print(f"Failed: {len(failed_tests)}")
    
    if failed_tests:
        print(f"\nFailed tests:")
        for test_name in failed_tests:
            print(f"  - {test_name}")
    
    success_rate = (passed_tests / total_tests) * 100 if total_tests > 0 else 0
    print(f"Success rate: {success_rate:.1f}%")
    
    if passed_tests == total_tests:
        print(f"\n🎉 All quick integration tests passed!")
        print(f"✅ MCP system basic integration is working correctly")
        return True
    else:
        print(f"\n⚠️  Some integration tests failed")
        print(f"🔧 Check the failed tests above for details")
        return False

if __name__ == "__main__":
    success = run_quick_integration_tests()
    
    if success:
        print(f"\n" + "🚀" * 20)
        print("MCP SYSTEM READY FOR NEXT PHASE!")
        print("✅ All core components validated")
        print("✅ Contracts and interfaces working")
        print("✅ Service architecture validated")
        print("🚀" * 20)
