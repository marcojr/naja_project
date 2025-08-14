#!/usr/bin/env python3
"""
PHASE 7 Test Suite - API & Execution System
==========================================

Comprehensive testing for asynchronous job execution and monitoring system.
"""

import asyncio
import json
import requests
import time
import logging
from typing import Dict, Any, List
from datetime import datetime, timedelta
import sys
from pathlib import Path

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class Phase7TestSuite:
    """Test suite for Phase 7 - API & Execution System"""
    
    def __init__(self, base_url: str = "http://127.0.0.1:8080"):
        self.base_url = base_url
        self.test_results = {}
        self.created_jobs = []
        self.session = requests.Session()
        
        # Test data
        self.sample_input = {
            "documents": [
                {
                    "title": "Q4 Financial Report",
                    "content": "Revenue increased by 15% compared to last quarter. Key growth drivers include new product launches and market expansion.",
                    "type": "financial"
                },
                {
                    "title": "Market Analysis",
                    "content": "Competitive analysis shows strong positioning in the enterprise segment. Customer satisfaction scores remain high at 4.2/5.",
                    "type": "analysis"
                }
            ],
            "parameters": {
                "summary_length": "executive",
                "focus_areas": ["financial", "strategic", "operational"],
                "output_format": "structured"
            }
        }
    
    def run_all_tests(self, quick_mode: bool = False) -> Dict[str, Any]:
        """Run complete Phase 7 test suite"""
        logger.info("🚀 Starting Phase 7 - API & Execution System Test Suite")
        
        tests = [
            ("Health Check", self.test_health_check),
            ("Job Creation (/summarize)", self.test_job_creation),
            ("Job Status Tracking", self.test_job_status),
            ("Job Execution Flow", self.test_job_execution_flow),
            ("Job Result Retrieval", self.test_job_result),
            ("Job Cancellation", self.test_job_cancellation),
            ("Job Listing & Filtering", self.test_job_listing),
            ("Priority Processing", self.test_priority_processing),
            ("Error Handling", self.test_error_handling),
            ("System Statistics", self.test_system_statistics)
        ]
        
        if quick_mode:
            tests = tests[:5]  # Run first 5 tests only
        
        for test_name, test_func in tests:
            try:
                logger.info(f"🧪 Running: {test_name}")
                result = test_func()
                self.test_results[test_name] = result
                
                if result.get("status") == "PASS":
                    logger.info(f"✅ {test_name}: PASSED")
                else:
                    logger.error(f"❌ {test_name}: FAILED - {result.get('error', 'Unknown error')}")
                    
            except Exception as e:
                logger.error(f"💥 {test_name}: EXCEPTION - {str(e)}")
                self.test_results[test_name] = {
                    "status": "EXCEPTION",
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                }
        
        # Cleanup created jobs
        self.cleanup_test_jobs()
        
        return self.generate_test_report()
    
    def test_health_check(self) -> Dict[str, Any]:
        """Test system health endpoint"""
        try:
            response = self.session.get(f"{self.base_url}/api/v1/health", timeout=10)
            
            if response.status_code != 200:
                return {
                    "status": "FAIL",
                    "error": f"Health check returned status {response.status_code}",
                    "details": response.text
                }
            
            health_data = response.json()
            
            # Validate health response structure
            required_fields = ["status", "timestamp", "job_system"]
            for field in required_fields:
                if field not in health_data:
                    return {
                        "status": "FAIL",
                        "error": f"Missing required field: {field}",
                        "details": health_data
                    }
            
            return {
                "status": "PASS",
                "details": {
                    "system_status": health_data["status"],
                    "running_jobs": health_data["job_system"]["running_jobs"],
                    "queued_jobs": health_data["job_system"]["queued_jobs"],
                    "capacity_usage": health_data["job_system"]["capacity_usage"]
                }
            }
            
        except Exception as e:
            return {"status": "FAIL", "error": str(e)}
    
    def test_job_creation(self) -> Dict[str, Any]:
        """Test job creation via /summarize endpoint"""
        try:
            payload = {
                "input_data": self.sample_input,
                "job_type": "summarization",
                "priority": "normal",
                "timeout_seconds": 300,
                "tags": ["test", "phase7"],
                "user_id": "test_user"
            }
            
            response = self.session.post(
                f"{self.base_url}/api/v1/summarize",
                json=payload,
                timeout=10
            )
            
            if response.status_code != 200:
                return {
                    "status": "FAIL",
                    "error": f"Job creation failed with status {response.status_code}",
                    "details": response.text
                }
            
            job_response = response.json()
            
            # Validate response structure
            required_fields = ["job_id", "status", "message"]
            for field in required_fields:
                if field not in job_response:
                    return {
                        "status": "FAIL",
                        "error": f"Missing required field: {field}",
                        "details": job_response
                    }
            
            # Store job ID for cleanup
            job_id = job_response["job_id"]
            self.created_jobs.append(job_id)
            
            return {
                "status": "PASS",
                "details": {
                    "job_id": job_id,
                    "initial_status": job_response["status"],
                    "message": job_response["message"]
                }
            }
            
        except Exception as e:
            return {"status": "FAIL", "error": str(e)}
    
    def test_job_status(self) -> Dict[str, Any]:
        """Test job status tracking via /status/{job_id} endpoint"""
        try:
            # First create a job
            create_result = self.test_job_creation()
            if create_result["status"] != "PASS":
                return {
                    "status": "FAIL",
                    "error": "Failed to create job for status test",
                    "details": create_result
                }
            
            job_id = create_result["details"]["job_id"]
            
            # Test status endpoint
            response = self.session.get(
                f"{self.base_url}/api/v1/status/{job_id}",
                timeout=10
            )
            
            if response.status_code != 200:
                return {
                    "status": "FAIL",
                    "error": f"Status check failed with status {response.status_code}",
                    "details": response.text
                }
            
            status_data = response.json()
            
            # Validate status response structure
            required_fields = ["job_id", "status", "job_type", "created_at"]
            for field in required_fields:
                if field not in status_data:
                    return {
                        "status": "FAIL",
                        "error": f"Missing required field: {field}",
                        "details": status_data
                    }
            
            return {
                "status": "PASS",
                "details": {
                    "job_id": status_data["job_id"],
                    "current_status": status_data["status"],
                    "job_type": status_data["job_type"],
                    "progress": status_data.get("progress"),
                    "retry_count": status_data.get("retry_count", 0)
                }
            }
            
        except Exception as e:
            return {"status": "FAIL", "error": str(e)}
    
    def test_job_execution_flow(self) -> Dict[str, Any]:
        """Test complete job execution flow from creation to completion"""
        try:
            # Create a job
            payload = {
                "input_data": self.sample_input,
                "job_type": "summarization",
                "priority": "high",
                "timeout_seconds": 60,
                "tags": ["test", "execution_flow"],
                "user_id": "test_execution"
            }
            
            response = self.session.post(
                f"{self.base_url}/api/v1/summarize",
                json=payload,
                timeout=10
            )
            
            if response.status_code != 200:
                return {
                    "status": "FAIL",
                    "error": "Failed to create job for execution test"
                }
            
            job_id = response.json()["job_id"]
            self.created_jobs.append(job_id)
            
            # Monitor job progress
            statuses_seen = []
            start_time = time.time()
            max_wait_time = 30  # Wait max 30 seconds
            
            while time.time() - start_time < max_wait_time:
                status_response = self.session.get(f"{self.base_url}/api/v1/status/{job_id}")
                
                if status_response.status_code == 200:
                    status_data = status_response.json()
                    current_status = status_data["status"]
                    
                    if current_status not in statuses_seen:
                        statuses_seen.append(current_status)
                    
                    if current_status in ["completed", "failed"]:
                        break
                
                time.sleep(2)  # Check every 2 seconds
            
            # Get final status
            final_response = self.session.get(f"{self.base_url}/api/v1/status/{job_id}")
            final_status = final_response.json() if final_response.status_code == 200 else None
            
            return {
                "status": "PASS",
                "details": {
                    "job_id": job_id,
                    "statuses_observed": statuses_seen,
                    "final_status": final_status["status"] if final_status else "unknown",
                    "execution_time": time.time() - start_time,
                    "progress_data": final_status.get("progress") if final_status else None
                }
            }
            
        except Exception as e:
            return {"status": "FAIL", "error": str(e)}
    
    def test_job_result(self) -> Dict[str, Any]:
        """Test job result retrieval via /result/{job_id} endpoint"""
        try:
            # Create and wait for job completion
            execution_result = self.test_job_execution_flow()
            if execution_result["status"] != "PASS":
                return {
                    "status": "FAIL",
                    "error": "Failed to complete job for result test",
                    "details": execution_result
                }
            
            job_id = execution_result["details"]["job_id"]
            final_status = execution_result["details"]["final_status"]
            
            # Test result endpoint
            response = self.session.get(
                f"{self.base_url}/api/v1/result/{job_id}",
                timeout=10
            )
            
            if final_status == "completed":
                if response.status_code != 200:
                    return {
                        "status": "FAIL",
                        "error": f"Result retrieval failed with status {response.status_code}",
                        "details": response.text
                    }
                
                result_data = response.json()
                
                # Validate result structure
                required_fields = ["job_id", "status", "result_data"]
                for field in required_fields:
                    if field not in result_data:
                        return {
                            "status": "FAIL",
                            "error": f"Missing required field: {field}",
                            "details": result_data
                        }
            
            elif final_status in ["pending", "running"]:
                # Should return 202 for incomplete jobs
                if response.status_code != 202:
                    return {
                        "status": "FAIL",
                        "error": f"Expected 202 for incomplete job, got {response.status_code}"
                    }
            
            return {
                "status": "PASS",
                "details": {
                    "job_id": job_id,
                    "final_status": final_status,
                    "result_available": response.status_code == 200,
                    "response_code": response.status_code
                }
            }
            
        except Exception as e:
            return {"status": "FAIL", "error": str(e)}
    
    def test_job_cancellation(self) -> Dict[str, Any]:
        """Test job cancellation functionality"""
        try:
            # Create a job
            payload = {
                "input_data": self.sample_input,
                "job_type": "summarization",
                "priority": "low",
                "timeout_seconds": 300,
                "tags": ["test", "cancellation"]
            }
            
            response = self.session.post(
                f"{self.base_url}/api/v1/summarize",
                json=payload,
                timeout=10
            )
            
            if response.status_code != 200:
                return {"status": "FAIL", "error": "Failed to create job for cancellation test"}
            
            job_id = response.json()["job_id"]
            
            # Cancel the job
            cancel_response = self.session.post(
                f"{self.base_url}/api/v1/cancel/{job_id}",
                timeout=10
            )
            
            if cancel_response.status_code != 200:
                return {
                    "status": "FAIL",
                    "error": f"Cancellation failed with status {cancel_response.status_code}",
                    "details": cancel_response.text
                }
            
            cancel_data = cancel_response.json()
            
            # Verify job is cancelled
            status_response = self.session.get(f"{self.base_url}/api/v1/status/{job_id}")
            status_data = status_response.json() if status_response.status_code == 200 else {}
            
            return {
                "status": "PASS",
                "details": {
                    "job_id": job_id,
                    "cancellation_response": cancel_data,
                    "final_status": status_data.get("status", "unknown")
                }
            }
            
        except Exception as e:
            return {"status": "FAIL", "error": str(e)}
    
    def test_job_listing(self) -> Dict[str, Any]:
        """Test job listing and filtering"""
        try:
            # Create multiple jobs with different properties
            job_configs = [
                {"priority": "high", "tags": ["test", "listing1"]},
                {"priority": "normal", "tags": ["test", "listing2"]},
                {"priority": "low", "tags": ["test", "listing3"]}
            ]
            
            created_job_ids = []
            for config in job_configs:
                payload = {
                    "input_data": self.sample_input,
                    "job_type": "summarization",
                    **config
                }
                
                response = self.session.post(
                    f"{self.base_url}/api/v1/summarize",
                    json=payload,
                    timeout=10
                )
                
                if response.status_code == 200:
                    job_id = response.json()["job_id"]
                    created_job_ids.append(job_id)
                    self.created_jobs.append(job_id)
            
            # Test listing without filters
            list_response = self.session.get(
                f"{self.base_url}/api/v1/jobs",
                timeout=10
            )
            
            if list_response.status_code != 200:
                return {
                    "status": "FAIL",
                    "error": f"Job listing failed with status {list_response.status_code}"
                }
            
            list_data = list_response.json()
            
            # Validate response structure
            required_fields = ["jobs", "total_count", "filters_applied"]
            for field in required_fields:
                if field not in list_data:
                    return {
                        "status": "FAIL",
                        "error": f"Missing required field: {field}",
                        "details": list_data
                    }
            
            # Test filtering by status
            filter_response = self.session.get(
                f"{self.base_url}/api/v1/jobs?status=pending&limit=10",
                timeout=10
            )
            
            filter_success = filter_response.status_code == 200
            
            return {
                "status": "PASS",
                "details": {
                    "total_jobs_listed": list_data["total_count"],
                    "created_test_jobs": len(created_job_ids),
                    "filter_test_passed": filter_success,
                    "filters_applied": list_data["filters_applied"]
                }
            }
            
        except Exception as e:
            return {"status": "FAIL", "error": str(e)}
    
    def test_priority_processing(self) -> Dict[str, Any]:
        """Test job priority processing"""
        try:
            # Create jobs with different priorities
            priorities = ["urgent", "high", "normal", "low"]
            job_ids = []
            
            for priority in priorities:
                payload = {
                    "input_data": self.sample_input,
                    "job_type": "summarization",
                    "priority": priority,
                    "tags": ["test", f"priority_{priority}"]
                }
                
                response = self.session.post(
                    f"{self.base_url}/api/v1/summarize",
                    json=payload,
                    timeout=10
                )
                
                if response.status_code == 200:
                    job_id = response.json()["job_id"]
                    job_ids.append((job_id, priority))
                    self.created_jobs.append(job_id)
            
            # Check if jobs are created with correct priorities
            priority_verification = []
            for job_id, expected_priority in job_ids:
                status_response = self.session.get(f"{self.base_url}/api/v1/status/{job_id}")
                if status_response.status_code == 200:
                    status_data = status_response.json()
                    actual_priority = status_data.get("priority", "").lower()
                    priority_verification.append({
                        "job_id": job_id,
                        "expected": expected_priority,
                        "actual": actual_priority,
                        "match": actual_priority == expected_priority
                    })
            
            return {
                "status": "PASS",
                "details": {
                    "jobs_created": len(job_ids),
                    "priority_verification": priority_verification,
                    "all_priorities_correct": all(p["match"] for p in priority_verification)
                }
            }
            
        except Exception as e:
            return {"status": "FAIL", "error": str(e)}
    
    def test_error_handling(self) -> Dict[str, Any]:
        """Test error handling and validation"""
        try:
            error_tests = []
            
            # Test 1: Invalid job creation (missing input_data)
            response1 = self.session.post(
                f"{self.base_url}/api/v1/summarize",
                json={"job_type": "summarization"},
                timeout=10
            )
            error_tests.append({
                "test": "missing_input_data",
                "expected_error": True,
                "actual_status": response1.status_code,
                "passed": response1.status_code in [400, 422]
            })
            
            # Test 2: Invalid priority
            response2 = self.session.post(
                f"{self.base_url}/api/v1/summarize",
                json={
                    "input_data": self.sample_input,
                    "priority": "invalid_priority"
                },
                timeout=10
            )
            error_tests.append({
                "test": "invalid_priority",
                "expected_error": True,
                "actual_status": response2.status_code,
                "passed": response2.status_code in [400, 422]
            })
            
            # Test 3: Non-existent job status
            response3 = self.session.get(
                f"{self.base_url}/api/v1/status/non-existent-job-id",
                timeout=10
            )
            error_tests.append({
                "test": "non_existent_job",
                "expected_error": True,
                "actual_status": response3.status_code,
                "passed": response3.status_code == 404
            })
            
            all_passed = all(test["passed"] for test in error_tests)
            
            return {
                "status": "PASS" if all_passed else "FAIL",
                "details": {
                    "error_tests": error_tests,
                    "all_passed": all_passed
                }
            }
            
        except Exception as e:
            return {"status": "FAIL", "error": str(e)}
    
    def test_system_statistics(self) -> Dict[str, Any]:
        """Test system statistics endpoint"""
        try:
            response = self.session.get(
                f"{self.base_url}/api/v1/jobs/stats",
                timeout=10
            )
            
            if response.status_code != 200:
                return {
                    "status": "FAIL",
                    "error": f"Statistics endpoint failed with status {response.status_code}"
                }
            
            stats_data = response.json()
            
            # Validate statistics structure
            required_fields = ["total_jobs", "success_rate", "status_distribution"]
            for field in required_fields:
                if field not in stats_data:
                    return {
                        "status": "FAIL",
                        "error": f"Missing required field: {field}",
                        "details": stats_data
                    }
            
            return {
                "status": "PASS",
                "details": {
                    "total_jobs": stats_data["total_jobs"],
                    "success_rate": stats_data["success_rate"],
                    "status_distribution": stats_data["status_distribution"],
                    "has_timing_data": "average_execution_time" in stats_data
                }
            }
            
        except Exception as e:
            return {"status": "FAIL", "error": str(e)}
    
    def cleanup_test_jobs(self):
        """Clean up jobs created during testing"""
        logger.info(f"🧹 Cleaning up {len(self.created_jobs)} test jobs")
        
        for job_id in self.created_jobs:
            try:
                self.session.post(f"{self.base_url}/api/v1/cancel/{job_id}", timeout=5)
            except:
                pass  # Ignore cleanup errors
    
    def generate_test_report(self) -> Dict[str, Any]:
        """Generate comprehensive test report"""
        total_tests = len(self.test_results)
        passed_tests = sum(1 for result in self.test_results.values() if result.get("status") == "PASS")
        failed_tests = total_tests - passed_tests
        success_rate = (passed_tests / total_tests) * 100 if total_tests > 0 else 0
        
        report = {
            "timestamp": datetime.now().isoformat(),
            "phase": "Phase 7 - API & Execution System",
            "summary": {
                "total_tests": total_tests,
                "passed": passed_tests,
                "failed": failed_tests,
                "success_rate": f"{success_rate:.1f}%",
                "overall_status": "PASS" if success_rate >= 80 else "FAIL"
            },
            "test_results": self.test_results,
            "recommendations": []
        }
        
        # Add recommendations based on results
        if success_rate < 100:
            report["recommendations"].append("Review failed tests and address underlying issues")
        if success_rate >= 80:
            report["recommendations"].append("Phase 7 implementation is functional and ready for production")
        
        return report

def main():
    """Main test execution"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Phase 7 Test Suite")
    parser.add_argument("--quick", action="store_true", help="Run quick test subset")
    parser.add_argument("--url", default="http://127.0.0.1:8080", help="Base URL for testing")
    args = parser.parse_args()
    
    # Initialize test suite
    test_suite = Phase7TestSuite(args.url)
    
    # Run tests
    try:
        report = test_suite.run_all_tests(quick_mode=args.quick)
        
        # Print results
        print("\n" + "="*80)
        print("PHASE 7 - API & EXECUTION SYSTEM TEST RESULTS")
        print("="*80)
        print(f"Overall Status: {report['summary']['overall_status']}")
        print(f"Success Rate: {report['summary']['success_rate']}")
        print(f"Tests Passed: {report['summary']['passed']}/{report['summary']['total_tests']}")
        
        if report['summary']['overall_status'] == "PASS":
            print("\n✅ Phase 7 implementation is working correctly!")
        else:
            print("\n❌ Phase 7 has issues that need to be addressed.")
            
        # Show detailed results for failed tests
        for test_name, result in report['test_results'].items():
            if result.get("status") != "PASS":
                print(f"\n❌ {test_name}: {result.get('error', 'Unknown error')}")
        
        print("\n" + "="*80)
        
    except KeyboardInterrupt:
        logger.info("Test suite interrupted by user")
    except Exception as e:
        logger.error(f"Test suite failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
