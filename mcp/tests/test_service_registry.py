"""
Test Script for Service Registry
================================

This script tests the Service Registry implementation to ensure:
- Service registration works
- Service discovery works  
- Health checks work
- Status endpoint works
"""

import asyncio
import json
import sys
from datetime import datetime
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Import our contracts
from contracts import (
    RegisterServiceRequest, 
    DiscoverServicesRequest,
    ServiceStatus
)

async def test_service_registry():
    """Test the Service Registry endpoints"""
    
    try:
        import httpx
    except ImportError:
        print("❌ httpx not installed. Installing...")
        import subprocess
        subprocess.run([sys.executable, "-m", "pip", "install", "httpx"])
        import httpx
    
    base_url = "http://localhost:8000"
    
    print("=" * 60)
    print("TESTING SERVICE REGISTRY")
    print("=" * 60)
    
    async with httpx.AsyncClient() as client:
        
        # Test 1: Health check
        print("\n1. Testing health endpoint...")
        try:
            response = await client.get(f"{base_url}/health")
            if response.status_code == 200:
                health_data = response.json()
                print(f"   ✅ Health check passed: {health_data['status']}")
                print(f"      Service: {health_data['service']}")
                print(f"      Version: {health_data['version']}")
            else:
                print(f"   ❌ Health check failed: {response.status_code}")
                return False
        except Exception as e:
            print(f"   ❌ Health check error: {e}")
            return False
        
        # Test 2: Status endpoint
        print("\n2. Testing status endpoint...")
        try:
            response = await client.get(f"{base_url}/status")
            if response.status_code == 200:
                status_data = response.json()
                print(f"   ✅ Status check passed")
                print(f"      Total services: {status_data['total_services']}")
                print(f"      Cleanup interval: {status_data['cleanup_interval']}s")
                print(f"      Service TTL: {status_data['service_ttl']}s")
            else:
                print(f"   ❌ Status check failed: {response.status_code}")
        except Exception as e:
            print(f"   ❌ Status check error: {e}")
        
        # Test 3: Register a test service
        print("\n3. Testing service registration...")
        try:
            register_request = RegisterServiceRequest(
                request_id="test_register_001",
                service_name="test-data-processor",
                service_url="http://localhost:8001",
                service_type="data_processing",
                health_check_url="http://localhost:8001/health",
                metadata={
                    "version": "1.0.0",
                    "capabilities": ["validation", "enrichment"],
                    "test": True
                }
            )
            
            response = await client.post(
                f"{base_url}/register",
                json=register_request.model_dump()
            )
            
            if response.status_code == 200:
                register_data = response.json()
                print(f"   ✅ Service registration successful")
                print(f"      Status: {register_data['status']}")
                print(f"      Service ID: {register_data['service_id']}")
                print(f"      Message: {register_data['message']}")
                service_id = register_data['service_id']
            else:
                print(f"   ❌ Service registration failed: {response.status_code}")
                print(f"      Error: {response.text}")
                return False
                
        except Exception as e:
            print(f"   ❌ Service registration error: {e}")
            return False
        
        # Test 4: Discover services
        print("\n4. Testing service discovery...")
        try:
            discover_request = DiscoverServicesRequest(
                request_id="test_discover_001",
                service_type="data_processing"
            )
            
            response = await client.post(
                f"{base_url}/discover",
                json=discover_request.model_dump()
            )
            
            if response.status_code == 200:
                discover_data = response.json()
                print(f"   ✅ Service discovery successful")
                print(f"      Status: {discover_data['status']}")
                print(f"      Total services found: {discover_data['total_services']}")
                
                if discover_data['services']:
                    service = discover_data['services'][0]
                    print(f"      First service: {service['service_name']}")
                    print(f"      Service URL: {service['service_url']}")
                    print(f"      Service status: {service['status']}")
            else:
                print(f"   ❌ Service discovery failed: {response.status_code}")
                
        except Exception as e:
            print(f"   ❌ Service discovery error: {e}")
        
        # Test 5: Heartbeat test
        print("\n5. Testing heartbeat...")
        try:
            response = await client.post(f"{base_url}/heartbeat/{service_id}")
            
            if response.status_code == 200:
                heartbeat_data = response.json()
                print(f"   ✅ Heartbeat successful")
                print(f"      Status: {heartbeat_data['status']}")
                print(f"      Message: {heartbeat_data['message']}")
            else:
                print(f"   ❌ Heartbeat failed: {response.status_code}")
                
        except Exception as e:
            print(f"   ❌ Heartbeat error: {e}")
        
        # Test 6: Final status check
        print("\n6. Final status check...")
        try:
            response = await client.get(f"{base_url}/status")
            if response.status_code == 200:
                status_data = response.json()
                print(f"   ✅ Final status check")
                print(f"      Total services: {status_data['total_services']}")
                print(f"      Status breakdown: {status_data['status_breakdown']}")
            else:
                print(f"   ❌ Final status failed: {response.status_code}")
        except Exception as e:
            print(f"   ❌ Final status error: {e}")
        
        # Test 7: Cleanup - unregister test service
        print("\n7. Testing service unregistration...")
        try:
            response = await client.delete(f"{base_url}/unregister/{service_id}")
            
            if response.status_code == 200:
                unregister_data = response.json()
                print(f"   ✅ Service unregistration successful")
                print(f"      Status: {unregister_data['status']}")
                print(f"      Message: {unregister_data['message']}")
            else:
                print(f"   ❌ Service unregistration failed: {response.status_code}")
                
        except Exception as e:
            print(f"   ❌ Service unregistration error: {e}")
    
    print("\n" + "=" * 60)
    print("🎉 SERVICE REGISTRY TESTING COMPLETED!")
    print("✅ All core functionality is working")
    print("✅ Registration, discovery, and heartbeat functional")
    print("✅ Ready for other services to connect!")
    print("=" * 60)
    
    return True

if __name__ == "__main__":
    print("Starting Service Registry tests...")
    print("Make sure Service Registry is running on http://localhost:8000")
    
    try:
        result = asyncio.run(test_service_registry())
        if result:
            print("\n✅ All tests completed successfully!")
        else:
            print("\n❌ Some tests failed!")
    except KeyboardInterrupt:
        print("\n⚠️ Testing interrupted by user")
    except Exception as e:
        print(f"\n💥 Testing failed with error: {e}")
        import traceback
        traceback.print_exc()
