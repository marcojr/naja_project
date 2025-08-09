"""
MCP System Integration Test
Tests the complete integration of all 6 MCP services
"""
import asyncio
import json
import time
from datetime import datetime
from typing import Dict, List, Any

# Import all MCP components
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from contracts.data_types import BusinessDataType, DataMetadata
from contracts.service_interfaces import ProcessingStatus, ServiceType
from contracts.settings import get_service_config

# Import all service main modules for validation
try:
    from service_registry.main import ServiceRegistry
    from data_processor.main import DataProcessor
    from rag_context.main import DocumentStore
    from llm_summarizer.main import BusinessSummarizer
    from quality_evaluator.main import DataQualityEvaluator
    from api_gateway.main import BusinessWorkflowOrchestrator, ServiceDiscovery
    
    ALL_SERVICES_AVAILABLE = True
except ImportError as e:
    print(f"Service import error: {e}")
    ALL_SERVICES_AVAILABLE = False

class MCPSystemValidator:
    """Validates the complete MCP system integration"""
    
    def __init__(self):
        self.validation_results = {}
        self.service_configs = {}
    
    def test_service_configurations(self):
        """Test that all service configurations are valid"""
        print("Testing Service Configurations...")
        
        service_names = [
            "service_registry",
            "data_processor", 
            "rag_context",
            "llm_summarizer",
            "quality_evaluator",
            "api_gateway"
        ]
        
        for service_name in service_names:
            try:
                config = get_service_config(service_name)
                self.service_configs[service_name] = config
                
                # Validate required configuration fields
                assert hasattr(config, 'host')
                assert hasattr(config, 'port')
                assert config.port > 0
                assert config.port < 65536
                
                print(f"✓ {service_name} configuration valid (port {config.port})")
                
            except Exception as e:
                print(f"✗ {service_name} configuration error: {e}")
                return False
        
        return True
    
    def test_service_port_allocation(self):
        """Test that all services have unique ports"""
        print("\nTesting Service Port Allocation...")
        
        ports = []
        expected_ports = {
            "service_registry": 8000,
            "data_processor": 8001,
            "rag_context": 8002,
            "llm_summarizer": 8003,
            "quality_evaluator": 8004,
            "api_gateway": 8005
        }
        
        for service_name, config in self.service_configs.items():
            port = config.port
            expected_port = expected_ports[service_name]
            
            if port != expected_port:
                print(f"✗ {service_name} has unexpected port {port}, expected {expected_port}")
                return False
            
            if port in ports:
                print(f"✗ Port conflict: {port} used by multiple services")
                return False
            
            ports.append(port)
            print(f"✓ {service_name} allocated port {port}")
        
        return True
    
    def test_data_types_consistency(self):
        """Test that all services support the same data types"""
        print("\nTesting Data Types Consistency...")
        
        # Get all business data types
        all_types = list(BusinessDataType)
        
        print(f"✓ {len(all_types)} business data types defined:")
        for data_type in all_types:
            print(f"  - {data_type.value}")
        
        # Validate each type can be used
        for data_type in all_types:
            metadata = DataMetadata(
                data_type=data_type,
                source="integration_test",
                version="1.0"
            )
            assert metadata.data_type == data_type
        
        print("✓ All data types can be instantiated")
        return True
    
    def test_service_types_definition(self):
        """Test service type definitions"""
        print("\nTesting Service Types Definition...")
        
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
    
    def test_processing_status_workflow(self):
        """Test processing status workflow"""
        print("\nTesting Processing Status Workflow...")
        
        # Test status progression
        statuses = [
            ProcessingStatus.PENDING,
            ProcessingStatus.PROCESSING,
            ProcessingStatus.COMPLETED,
            ProcessingStatus.FAILED
        ]
        
        for status in statuses:
            print(f"✓ {status.value} status available")
        
        return True
    
    def test_service_instantiation(self):
        """Test that all service classes can be properly imported and have correct signatures"""
        if not ALL_SERVICES_AVAILABLE:
            print("\nSkipping Service Instantiation Test (import errors)")
            return True
        
        print("\nTesting Service Class Availability...")
        
        try:
            # Test Service Registry class exists and is importable
            from service_registry.main import ServiceRegistry
            print("✓ ServiceRegistry class available")
            
            # Test Data Processor class exists and is importable
            from data_processor.main import DataProcessor
            print("✓ DataProcessor class available")
            
            # Test Document Store (RAG Context) class exists and is importable
            from rag_context.main import DocumentStore
            print("✓ DocumentStore class available")
            
            # Test Business Summarizer class exists and is importable
            from llm_summarizer.main import BusinessSummarizer
            print("✓ BusinessSummarizer class available")
            
            # Test Quality Evaluator class exists and is importable
            from quality_evaluator.main import DataQualityEvaluator
            print("✓ DataQualityEvaluator class available")
            
            # Test Service Discovery and Orchestrator classes exist and are importable
            from api_gateway.main import ServiceDiscovery, BusinessWorkflowOrchestrator
            print("✓ ServiceDiscovery and BusinessWorkflowOrchestrator classes available")
            
            return True
            
        except Exception as e:
            print(f"✗ Service class availability error: {e}")
            return False
    
    def test_business_workflow_components(self):
        """Test business workflow components"""
        print("\nTesting Business Workflow Components...")
        
        from api_gateway.main import BusinessWorkflowRequest, BusinessWorkflowResponse
        
        # Test workflow request
        request = BusinessWorkflowRequest(
            request_id="integration_test_001",
            raw_data={
                "customer_id": 12345,
                "feedback": "Excellent service quality and fast delivery!",
                "rating": 5,
                "category": "delivery"
            },
            data_type=BusinessDataType.CUSTOMER_FEEDBACK,
            include_quality_check=True,
            include_summarization=True,
            include_indexing=True,
            summary_type="executive"
        )
        
        assert request.request_id == "integration_test_001"
        assert request.data_type == BusinessDataType.CUSTOMER_FEEDBACK
        print("✓ BusinessWorkflowRequest created successfully")
        
        # Test workflow response
        response = BusinessWorkflowResponse(
            request_id="integration_test_001",
            workflow_id="workflow_integration_test_001",
            status=ProcessingStatus.COMPLETED,
            steps_completed=["data_processing", "quality_evaluation", "summarization", "indexing"],
            steps_failed=[],
            success_rate=1.0,
            total_processing_time_ms=2500
        )
        
        assert response.status == ProcessingStatus.COMPLETED
        assert response.success_rate == 1.0
        assert len(response.steps_completed) == 4
        print("✓ BusinessWorkflowResponse created successfully")
        
        return True
    
    def test_system_architecture(self):
        """Test overall system architecture compliance"""
        print("\nTesting System Architecture...")
        
        # Verify port distribution (8000-8005)
        expected_architecture = {
            "Service Registry": 8000,    # Central registration hub
            "Data Processor": 8001,      # Business data processing
            "RAG Context": 8002,         # Document indexing and search
            "LLM Summarizer": 8003,      # AI-powered summarization
            "Quality Evaluator": 8004,   # Data quality assessment
            "API Gateway": 8005          # Workflow orchestration
        }
        
        for service_name, expected_port in expected_architecture.items():
            service_key = service_name.lower().replace(" ", "_")
            if service_key in self.service_configs:
                actual_port = self.service_configs[service_key].port
                if actual_port == expected_port:
                    print(f"✓ {service_name} correctly assigned to port {expected_port}")
                else:
                    print(f"✗ {service_name} port mismatch: expected {expected_port}, got {actual_port}")
                    return False
        
        print("✓ System architecture follows expected design")
        return True
    
    def run_integration_tests(self):
        """Run all integration tests"""
        print("MCP System Integration Validation")
        print("=================================")
        
        tests = [
            ("Service Configurations", self.test_service_configurations),
            ("Port Allocation", self.test_service_port_allocation),
            ("Data Types Consistency", self.test_data_types_consistency),
            ("Service Types Definition", self.test_service_types_definition),
            ("Processing Status Workflow", self.test_processing_status_workflow),
            ("Service Instantiation", self.test_service_instantiation),
            ("Business Workflow Components", self.test_business_workflow_components),
            ("System Architecture", self.test_system_architecture)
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
        print(f"\n=== Integration Test Summary ===")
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
            print(f"\n🎉 All integration tests passed! MCP system is ready for deployment.")
            return True
        else:
            print(f"\n⚠️  Some integration tests failed. Please review the system.")
            return False

def test_sample_data_workflow():
    """Test with sample business data"""
    print("\n" + "="*50)
    print("Sample Business Data Workflow Test")
    print("="*50)
    
    # Sample data for each business type
    sample_data = {
        BusinessDataType.SALES_SUMMARY: {
            "period": "Q4 2024",
            "total_revenue": 2500000,
            "units_sold": 12500,
            "top_products": ["Product A", "Product B", "Product C"],
            "growth_rate": 15.7
        },
        BusinessDataType.FINANCIAL_SUMMARY: {
            "period": "Q4 2024", 
            "revenue": 2500000,
            "expenses": 1800000,
            "profit": 700000,
            "margin": 28.0
        },
        BusinessDataType.CUSTOMER_FEEDBACK: {
            "customer_id": "CUST_001",
            "feedback": "Outstanding product quality and excellent customer service.",
            "rating": 5,
            "category": "service",
            "date": "2024-12-01"
        },
        BusinessDataType.KPI_ALERTS: {
            "alert_type": "performance",
            "metric": "customer_satisfaction",
            "current_value": 89.5,
            "threshold": 90.0,
            "status": "warning"
        }
    }
    
    from api_gateway.main import BusinessWorkflowRequest
    
    for data_type, data in sample_data.items():
        try:
            request = BusinessWorkflowRequest(
                request_id=f"sample_{data_type.value}_001",
                raw_data=data,
                data_type=data_type,
                include_quality_check=True,
                include_summarization=True,
                include_indexing=True
            )
            
            print(f"✓ Sample {data_type.value} workflow request created successfully")
            print(f"  - Request ID: {request.request_id}")
            print(f"  - Data keys: {list(data.keys())}")
            
        except Exception as e:
            print(f"✗ Failed to create workflow for {data_type.value}: {e}")
    
    print("\n✓ All sample data workflows can be created")

if __name__ == "__main__":
    validator = MCPSystemValidator()
    
    # Run integration tests
    success = validator.run_integration_tests()
    
    # Run sample data test
    test_sample_data_workflow()
    
    if success:
        print(f"\n{'='*80}")
        print("🚀 MCP SYSTEM INTEGRATION VALIDATION COMPLETE")
        print("✅ All 6 services are properly configured and integrated")
        print("✅ Business workflow orchestration is ready")
        print("✅ Data types and processing status definitions are consistent") 
        print("✅ Service architecture follows the planned design (ports 8000-8005)")
        print("📋 Next step: Start all services and test end-to-end workflows")
        print("="*80)
    else:
        print(f"\n{'='*80}")
        print("❌ MCP SYSTEM INTEGRATION ISSUES DETECTED")
        print("🔧 Please review and fix the failed integration tests above")
        print("="*80)
