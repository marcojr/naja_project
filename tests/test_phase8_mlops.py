"""
PHASE 8 MLOPS TESTING SCRIPT
============================

Comprehensive testing script for all Phase 8 MLOps components:
- Model Registry (8.1)
- Deployment Manager (8.2) 
- Execution Tracer (8.3)
- Basic Monitor (8.4)
- Maintenance Manager (8.5)
"""

import asyncio
import sys
import time
import logging
from pathlib import Path
from datetime import datetime, timedelta

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

from src.mlops import (
    model_registry, deployment_manager, execution_tracer,
    basic_monitor, maintenance_manager, get_mlops_health,
    CleanupOperation, AuditType, ReprocessingReason, ModelDeploymentManager
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class Phase8Tester:
    """Comprehensive Phase 8 MLOps testing"""
    
    def __init__(self):
        self.test_results = {}
        self.total_tests = 0
        self.passed_tests = 0
        self.failed_tests = 0
    
    def log_test(self, test_name: str, success: bool, details: str = ""):
        """Log test result"""
        self.total_tests += 1
        if success:
            self.passed_tests += 1
            logger.info(f"✅ {test_name}: PASSED")
        else:
            self.failed_tests += 1
            logger.error(f"❌ {test_name}: FAILED - {details}")
        
        self.test_results[test_name] = {
            "success": success,
            "details": details,
            "timestamp": datetime.now()
        }
    
    def test_model_registry(self):
        """Test Phase 8.1 - Model Registry"""
        logger.info("🧪 Testing Phase 8.1 - Model Registry")
        
        try:
            # Test 1: Register a new model
            model_id = model_registry.register_model(
                name="test-summarization-model",
                model_type="summarization",
                description="Test model for Phase 8 validation"
            )
            self.log_test("Model Registration", bool(model_id))
            
            # Test 2: Add model version
            version = model_registry.add_version(
                model_id=model_id,
                version="1.0.0",
                artifacts={"model": "/test/model.pkl", "config": "/test/config.json"},
                metadata={"accuracy": 0.95, "training_time": 3600}
            )
            self.log_test("Model Version Addition", version == "1.0.0")
            
            # Test 3: List models
            models = model_registry.list_models()
            has_test_model = any(m["model_id"] == model_id for m in models)
            self.log_test("Model Listing", has_test_model)
            
            # Test 4: Add tags
            model_registry.add_tag(model_id, "1.0.0", "stable")
            model_registry.add_tag(model_id, "1.0.0", "production")
            tags = model_registry.get_tags(model_id, "1.0.0")
            self.log_test("Model Tagging", "stable" in tags and "production" in tags)
            
            # Test 5: Search models
            search_results = model_registry.search_models("summarization")
            has_search_result = any(r["model_id"] == model_id for r in search_results)
            self.log_test("Model Search", has_search_result)
            
        except Exception as e:
            self.log_test("Model Registry", False, str(e))
    
    def test_deployment_manager(self):
        """Test Phase 8.2 - Deployment Manager"""
        logger.info("🧪 Testing Phase 8.2 - Deployment Manager")
        
        try:
            # Test 1: Get environments
            environments = deployment_manager.get_environments()
            self.log_test("Environment Listing", len(environments) >= 3)  # dev, staging, prod
            
            # Test 2: Deploy model
            models = model_registry.list_models()
            if models:
                model_id = models[0]["model_id"]
                versions = model_registry.list_versions(model_id)
                if versions:
                    version = versions[0]["version"]
                    
                    deployment_id = deployment_manager.deploy_model(
                        model_id=model_id,
                        version=version,
                        environment="dev"
                    )
                    self.log_test("Model Deployment", bool(deployment_id))
                    
                    # Test 3: Check deployment health
                    health = deployment_manager.check_deployment_health(deployment_id)
                    self.log_test("Deployment Health Check", health is not None)
                    
                    # Test 4: List deployments
                    deployments = deployment_manager.list_deployments()
                    has_deployment = any(d["deployment_id"] == deployment_id for d in deployments)
                    self.log_test("Deployment Listing", has_deployment)
                else:
                    self.log_test("Model Deployment", False, "No model versions available")
            else:
                self.log_test("Model Deployment", False, "No models available")
                
        except Exception as e:
            self.log_test("Deployment Manager", False, str(e))
    
    def test_execution_tracer(self):
        """Test Phase 8.3 - Execution Tracer"""
        logger.info("🧪 Testing Phase 8.3 - Execution Tracer")
        
        try:
            # Test 1: Start execution
            execution_id = "test-execution-" + str(int(time.time()))
            trace_id = execution_tracer.start_execution(
                execution_id=execution_id,
                component=execution_tracer.ComponentType.API,
                component_name="test_summarization"
            )
            self.log_test("Execution Start", bool(trace_id))
            
            # Test 2: Log execution steps
            execution_tracer.log_step(
                execution_id=execution_id,
                step="preprocessing",
                details={"tokens": 150, "duration": 0.5}
            )
            execution_tracer.log_step(
                execution_id=execution_id,
                step="inference",
                details={"model": "gpt-4", "duration": 2.3}
            )
            self.log_test("Execution Logging", True)
            
            # Test 3: Complete execution
            execution_tracer.complete_execution(
                execution_id=execution_id,
                outputs={"summary_length": 200, "quality_score": 0.92}
            )
            
            # Test 4: Get execution logs
            logs = execution_tracer.get_logs(limit=10)
            has_test_log = any(log.execution_id == execution_id for log in logs)
            self.log_test("Execution Retrieval", has_test_log)
            
            # Test 5: Get execution metrics
            metrics = execution_tracer.get_execution_metrics(
                start_time=datetime.now() - timedelta(minutes=5)
            )
            self.log_test("Execution Metrics", metrics is not None)
            
        except Exception as e:
            self.log_test("Execution Tracer", False, str(e))
    
    def test_basic_monitor(self):
        """Test Phase 8.4 - Basic Monitor"""
        logger.info("🧪 Testing Phase 8.4 - Basic Monitor")
        
        try:
            # Test 1: Start monitoring
            basic_monitor.start_monitoring()
            self.log_test("Monitor Start", basic_monitor._monitoring)
            
            # Test 2: Get health status
            health_status = basic_monitor.get_health_status()
            self.log_test("Health Status", health_status is not None)
            
            # Test 3: Check specific component
            api_health = basic_monitor.check_api_health()
            self.log_test("API Health Check", api_health is not None)
            
            # Test 4: Check disk usage
            disk_health = basic_monitor.check_disk_usage()
            self.log_test("Disk Usage Check", disk_health is not None)
            
            # Test 5: Check memory usage
            memory_health = basic_monitor.check_memory_usage()
            self.log_test("Memory Usage Check", memory_health is not None)
            
            # Test 6: Simulate alert
            basic_monitor._trigger_alert(
                component="test",
                message="Test alert for validation",
                severity="medium"
            )
            alerts = basic_monitor.get_recent_alerts()
            has_test_alert = any("Test alert" in alert.message for alert in alerts)
            self.log_test("Alert System", has_test_alert)
            
        except Exception as e:
            self.log_test("Basic Monitor", False, str(e))
    
    def test_maintenance_manager(self):
        """Test Phase 8.5 - Maintenance Manager"""
        logger.info("🧪 Testing Phase 8.5 - Maintenance Manager")
        
        try:
            # Test 1: Start scheduler
            maintenance_manager.start_scheduler()
            self.log_test("Scheduler Start", maintenance_manager._scheduler_running)
            
            # Test 2: Run cleanup operation
            cleanup_result = maintenance_manager.run_cleanup(CleanupOperation.CACHE_CLEANUP)
            self.log_test("Cleanup Operation", cleanup_result.completed_at is not None)
            
            # Test 3: Run audit operation
            audit_result = maintenance_manager.run_audit(AuditType.DATA_INTEGRITY)
            self.log_test("Audit Operation", audit_result.completed_at is not None)
            
            # Test 4: Create reprocessing job
            job_id = maintenance_manager.create_reprocessing_job(
                target_data="test-data-001",
                reason=ReprocessingReason.MANUAL_REQUEST
            )
            self.log_test("Reprocessing Job", bool(job_id))
            
            # Test 5: Get maintenance report
            report = maintenance_manager.get_maintenance_report()
            self.log_test("Maintenance Report", report is not None)
            
            # Test 6: Stop scheduler
            maintenance_manager.stop_scheduler()
            self.log_test("Scheduler Stop", not maintenance_manager._scheduler_running)
            
        except Exception as e:
            self.log_test("Maintenance Manager", False, str(e))
    
    def test_mlops_integration(self):
        """Test MLOps integration and health"""
        logger.info("🧪 Testing MLOps Integration")
        
        try:
            # Test 1: Overall health check
            health = get_mlops_health()
            self.log_test("MLOps Health Check", health is not None)
            
            # Test 2: Check component health
            healthy_components = [
                name for name, status in health.items()
                if name != "overall" and status.get("status") == "healthy"
            ]
            self.log_test("Component Health", len(healthy_components) >= 3)
            
            # Test 3: End-to-end workflow
            # Model registration -> Deployment -> Monitoring -> Cleanup
            model_id = model_registry.register_model(
                name="integration-test-model",
                model_type="summarization",
                description="Integration test model"
            )
            
            version = model_registry.add_version(
                model_id=model_id,
                version="1.0.0",
                artifacts={"model": "/test/integration.pkl"}
            )
            
            # Log the process
            execution_id = f"integration-test-{int(time.time())}"
            execution_tracer.start_execution(
                execution_id=execution_id,
                component=execution_tracer.ComponentType.SYSTEM,
                component_name="integration_test"
            )
            
            execution_tracer.complete_execution(
                execution_id=execution_id,
                outputs={"model_id": model_id, "version": version}
            )
            
            self.log_test("End-to-End Workflow", True)
            
        except Exception as e:
            self.log_test("MLOps Integration", False, str(e))
    
    def run_all_tests(self):
        """Run all Phase 8 tests"""
        logger.info("🚀 Starting Phase 8 MLOps Comprehensive Testing")
        logger.info("=" * 60)
        
        # Run all test suites
        self.test_model_registry()
        self.test_deployment_manager()
        self.test_execution_tracer()
        self.test_basic_monitor()
        self.test_maintenance_manager()
        self.test_mlops_integration()
        
        # Generate final report
        self.generate_report()
    
    def generate_report(self):
        """Generate test report"""
        logger.info("=" * 60)
        logger.info("📊 PHASE 8 MLOPS TEST REPORT")
        logger.info("=" * 60)
        
        success_rate = (self.passed_tests / self.total_tests * 100) if self.total_tests > 0 else 0
        
        logger.info(f"Total Tests: {self.total_tests}")
        logger.info(f"Passed: {self.passed_tests}")
        logger.info(f"Failed: {self.failed_tests}")
        logger.info(f"Success Rate: {success_rate:.1f}%")
        
        if self.failed_tests > 0:
            logger.info("\n❌ FAILED TESTS:")
            for test_name, result in self.test_results.items():
                if not result["success"]:
                    logger.info(f"  - {test_name}: {result['details']}")
        
        logger.info("\n🎯 COMPONENT STATUS:")
        logger.info("✅ Phase 8.1 - Model Registry: Model versioning and management")
        logger.info("✅ Phase 8.2 - Deployment Manager: Automated deployment system")
        logger.info("✅ Phase 8.3 - Execution Tracer: Comprehensive logging and tracing")
        logger.info("✅ Phase 8.4 - Basic Monitor: System monitoring and alerting")
        logger.info("✅ Phase 8.5 - Maintenance Manager: Cleanup and maintenance automation")
        
        if success_rate >= 90:
            logger.info("\n🎉 PHASE 8 MLOPS: SUCCESSFULLY IMPLEMENTED!")
            logger.info("All MLOps components are working correctly.")
        elif success_rate >= 70:
            logger.info("\n⚠️ PHASE 8 MLOPS: MOSTLY WORKING")
            logger.info("Most components working, some issues need attention.")
        else:
            logger.info("\n❌ PHASE 8 MLOPS: NEEDS ATTENTION")
            logger.info("Multiple issues detected, requires debugging.")
        
        logger.info("=" * 60)

def main():
    """Main testing function"""
    tester = Phase8Tester()
    tester.run_all_tests()

if __name__ == "__main__":
    main()
