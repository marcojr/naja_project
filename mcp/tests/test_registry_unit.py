"""
Unit Tests for Service Registry
==============================

Tests the ServiceRegistry class directly without HTTP server.
This allows us to test the core logic without network dependencies.
"""

import asyncio
import uuid
from datetime import datetime, timedelta
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Import what we need
from contracts import (
    RegisterServiceRequest, DiscoverServicesRequest,
    ServiceStatus, ProcessingStatus, ServiceRegistrySettings
)

# Import the ServiceRegistry class directly
sys.path.insert(0, str(Path(__file__).parent.parent / "service_registry"))
from main import ServiceRegistry

async def test_service_registry_unit():
    """Test ServiceRegistry class functionality"""
    
    print("=" * 60)
    print("SERVICE REGISTRY UNIT TESTS")
    print("=" * 60)
    
    # Create test configuration
    settings = ServiceRegistrySettings(
        service_ttl=30,  # 30 seconds for testing
        cleanup_interval=5,  # 5 seconds for testing
        max_services=10
    )
    
    # Initialize registry
    registry = ServiceRegistry(settings)
    
    tests_passed = 0
    tests_total = 0
    
    # Test 1: Basic service registration
    print("\n1. Testing service registration...")
    tests_total += 1
    try:
        register_request = RegisterServiceRequest(
            request_id="test_001",
            service_name="test-data-processor",
            service_url="http://localhost:8001",
            service_type="data_processing",
            metadata={"version": "1.0.0", "test": True}
        )
        
        response = await registry.register_service(register_request)
        
        assert response.status == ProcessingStatus.COMPLETED
        assert response.service_id is not None
        assert response.registration_expiry is not None
        assert "registered successfully" in response.message.lower()
        
        service_id = response.service_id
        print("   ✅ Service registration successful")
        print(f"      Service ID: {service_id}")
        print(f"      Status: {response.status}")
        tests_passed += 1
        
    except Exception as e:
        print(f"   ❌ Service registration failed: {e}")
    
    # Test 2: Service discovery
    print("\n2. Testing service discovery...")
    tests_total += 1
    try:
        discover_request = DiscoverServicesRequest(
            request_id="test_002",
            service_type="data_processing"
        )
        
        response = await registry.discover_services(discover_request)
        
        assert response.status == ProcessingStatus.COMPLETED
        assert response.total_services == 1
        assert len(response.services) == 1
        assert response.services[0].service_name == "test-data-processor"
        
        print("   ✅ Service discovery successful")
        print(f"      Services found: {response.total_services}")
        print(f"      First service: {response.services[0].service_name}")
        tests_passed += 1
        
    except Exception as e:
        print(f"   ❌ Service discovery failed: {e}")
    
    # Test 3: Heartbeat update
    print("\n3. Testing heartbeat update...")
    tests_total += 1
    try:
        # Get service before heartbeat
        old_heartbeat = registry.services[service_id].last_heartbeat
        
        # Wait a moment
        await asyncio.sleep(0.1)
        
        # Update heartbeat
        success = await registry.update_service_heartbeat(service_id)
        
        assert success == True
        new_heartbeat = registry.services[service_id].last_heartbeat
        assert new_heartbeat > old_heartbeat
        assert registry.services[service_id].status == ServiceStatus.HEALTHY
        
        print("   ✅ Heartbeat update successful")
        print(f"      Heartbeat updated: {new_heartbeat > old_heartbeat}")
        print(f"      Service status: {registry.services[service_id].status}")
        tests_passed += 1
        
    except Exception as e:
        print(f"   ❌ Heartbeat update failed: {e}")
    
    # Test 4: Service filtering
    print("\n4. Testing service filtering...")
    tests_total += 1
    try:
        # Register another service with different type
        register_request2 = RegisterServiceRequest(
            request_id="test_003",
            service_name="test-llm-summarizer",
            service_url="http://localhost:8003",
            service_type="summarization",
            metadata={"version": "1.0.0", "test": True}
        )
        
        response2 = await registry.register_service(register_request2)
        service_id2 = response2.service_id
        
        # Test discovery with filter
        discover_request = DiscoverServicesRequest(
            request_id="test_004",
            service_type="summarization"
        )
        
        response = await registry.discover_services(discover_request)
        
        assert response.status == ProcessingStatus.COMPLETED
        assert response.total_services == 1
        assert response.services[0].service_type == "summarization"
        
        print("   ✅ Service filtering successful")
        print(f"      Filtered services: {response.total_services}")
        print(f"      Service type: {response.services[0].service_type}")
        tests_passed += 1
        
    except Exception as e:
        print(f"   ❌ Service filtering failed: {e}")
    
    # Test 5: Registry status
    print("\n5. Testing registry status...")
    tests_total += 1
    try:
        status = await registry.get_service_status()
        
        assert "total_services" in status
        assert "status_breakdown" in status
        assert status["total_services"] == 2  # We registered 2 services
        
        print("   ✅ Registry status successful")
        print(f"      Total services: {status['total_services']}")
        print(f"      Status breakdown: {status['status_breakdown']}")
        tests_passed += 1
        
    except Exception as e:
        print(f"   ❌ Registry status failed: {e}")
    
    # Test 6: Service unregistration
    print("\n6. Testing service unregistration...")
    tests_total += 1
    try:
        success = await registry.unregister_service(service_id)
        
        assert success == True
        assert service_id not in registry.services
        
        # Verify service count decreased
        status = await registry.get_service_status()
        assert status["total_services"] == 1
        
        print("   ✅ Service unregistration successful")
        print(f"      Service removed: {success}")
        print(f"      Remaining services: {status['total_services']}")
        tests_passed += 1
        
    except Exception as e:
        print(f"   ❌ Service unregistration failed: {e}")
    
    # Test 7: Invalid service operations
    print("\n7. Testing invalid operations...")
    tests_total += 1
    try:
        # Try to update heartbeat for non-existent service
        fake_id = str(uuid.uuid4())
        success = await registry.update_service_heartbeat(fake_id)
        assert success == False
        
        # Try to unregister non-existent service
        success = await registry.unregister_service(fake_id)
        assert success == False
        
        print("   ✅ Invalid operations handled correctly")
        print("      Non-existent service operations rejected")
        tests_passed += 1
        
    except Exception as e:
        print(f"   ❌ Invalid operations test failed: {e}")
    
    # Summary
    print("\n" + "=" * 60)
    print("TEST RESULTS SUMMARY")
    print("=" * 60)
    print(f"Tests passed: {tests_passed}/{tests_total}")
    
    if tests_passed == tests_total:
        print("\n🎉 ALL UNIT TESTS PASSED!")
        print("✅ Service Registry core functionality is working")
        print("✅ Registration, discovery, heartbeat functional")
        print("✅ Filtering and status reporting working")
        print("✅ Error handling is robust")
        print("✅ Ready for HTTP server testing!")
    else:
        print(f"\n⚠️ {tests_total - tests_passed} test(s) failed")
        print("Please check the implementation")
    
    return tests_passed == tests_total

def main():
    """Run all unit tests"""
    print("Starting Service Registry unit tests...")
    print("Testing core functionality without HTTP server...")
    
    try:
        result = asyncio.run(test_service_registry_unit())
        if result:
            print("\n✅ All unit tests completed successfully!")
            print("🚀 Service Registry is ready for deployment!")
        else:
            print("\n❌ Some unit tests failed!")
    except Exception as e:
        print(f"\n💥 Testing failed with error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
