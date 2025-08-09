"""
NAJA Phase 4 - Comprehensive End-to-End Test
===========================================

Tests the complete NAJA Phase 4 implementation from start to finish:
- GPU mandatory validation
- Phi-3.5-Mini integration 
- Context enhancement with RAG
- Production pipeline
- FastAPI integration
- Sample data generation testing
"""

import asyncio
import json
import time
import sys
import traceback
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List

# Add paths
current_dir = Path(__file__).parent
parent_dir = current_dir.parent
sys.path.insert(0, str(parent_dir))
sys.path.insert(0, str(parent_dir / "src"))
sys.path.insert(0, str(parent_dir / "src" / "core"))
sys.path.insert(0, str(parent_dir / "src" / "api"))

class NAJAComprehensiveTest:
    """Complete end-to-end test of NAJA Phase 4 system"""
    
    def __init__(self):
        self.test_results = {
            "start_time": datetime.now().isoformat(),
            "tests": {},
            "summary": {},
            "errors": []
        }
        self.total_tests = 0
        self.passed_tests = 0
        self.failed_tests = 0
    
    def log_test(self, test_name: str, status: str, details: Dict = None, error: str = None):
        """Log test result"""
        self.total_tests += 1
        if status == "PASS":
            self.passed_tests += 1
            print(f"✅ {test_name}: {status}")
        else:
            self.failed_tests += 1
            print(f"❌ {test_name}: {status}")
            if error:
                print(f"   Error: {error}")
        
        self.test_results["tests"][test_name] = {
            "status": status,
            "timestamp": datetime.now().isoformat(),
            "details": details or {},
            "error": error
        }
    
    def test_1_gpu_detection(self):
        """Test 1: GPU Detection and CUDA Availability"""
        print("\n🔍 Test 1: GPU Detection and CUDA Availability")
        print("-" * 50)
        
        try:
            import torch
            
            # Check CUDA availability
            cuda_available = torch.cuda.is_available()
            if not cuda_available:
                self.log_test("GPU Detection", "FAIL", error="CUDA not available")
                return False
            
            # Check GPU count
            gpu_count = torch.cuda.device_count()
            if gpu_count < 1:
                self.log_test("GPU Detection", "FAIL", error="No GPUs detected")
                return False
            
            # Check RTX 3080 specifically
            gpu_name = torch.cuda.get_device_name(0)
            gpu_memory = torch.cuda.get_device_properties(0).total_memory / (1024**3)
            
            details = {
                "cuda_available": cuda_available,
                "gpu_count": gpu_count,
                "gpu_name": gpu_name,
                "gpu_memory_gb": round(gpu_memory, 1)
            }
            
            print(f"   CUDA Available: {cuda_available}")
            print(f"   GPU Count: {gpu_count}")
            print(f"   GPU Name: {gpu_name}")
            print(f"   GPU Memory: {gpu_memory:.1f}GB")
            
            if "RTX 3080" in gpu_name:
                self.log_test("GPU Detection", "PASS", details)
                return True
            else:
                self.log_test("GPU Detection", "WARN", details, f"Expected RTX 3080, got {gpu_name}")
                return True  # Still pass for other GPUs
                
        except Exception as e:
            self.log_test("GPU Detection", "FAIL", error=str(e))
            return False
    
    def test_2_phi35_integration(self):
        """Test 2: Phi-3.5-Mini Integration with GPU Mandatory"""
        print("\n🔍 Test 2: Phi-3.5-Mini Integration")
        print("-" * 50)
        
        try:
            from src.core.phi35_integration import Phi35BusinessSummarizer
            from src.core.dynamic_prompts import BusinessDataType, SummaryStyle
            
            # Initialize summarizer (should enforce GPU)
            start_time = time.time()
            summarizer = Phi35BusinessSummarizer()
            init_time = time.time() - start_time
            
            print(f"   Initialization Time: {init_time:.2f}s")
            
            # Test summarization
            test_data = {
                "period": "Q1 2025 Test",
                "total_revenue": 1000000,
                "growth_rate": 15.0,
                "new_customers": 100,
                "customer_retention": 95.0
            }
            
            start_time = time.time()
            result = summarizer.summarize_business_data(
                business_data=test_data,
                data_type=BusinessDataType.SALES_SUMMARY,
                style=SummaryStyle.EXECUTIVE,
                max_words=100
            )
            processing_time = time.time() - start_time
            
            details = {
                "init_time": init_time,
                "processing_time": processing_time,
                "confidence_score": result.confidence_score,
                "summary_length": len(result.summary),
                "gpu_memory_used": result.metadata.get("gpu_memory_used", 0)
            }
            
            print(f"   Processing Time: {processing_time:.2f}s")
            print(f"   Confidence: {result.confidence_score:.3f}")
            print(f"   Summary Length: {len(result.summary)} chars")
            print(f"   GPU Memory: {details['gpu_memory_used']:.1f}GB")
            
            # Cleanup
            summarizer.cleanup()
            
            if result.confidence_score > 0.7 and len(result.summary) > 50:
                self.log_test("Phi-3.5-Mini Integration", "PASS", details)
                return True
            else:
                self.log_test("Phi-3.5-Mini Integration", "FAIL", details, "Low confidence or short summary")
                return False
                
        except Exception as e:
            self.log_test("Phi-3.5-Mini Integration", "FAIL", error=str(e))
            traceback.print_exc()
            return False
    
    async def test_3_context_enhancement(self):
        """Test 3: Context Enhancement with RAG"""
        print("\n🔍 Test 3: Context Enhancement with RAG")
        print("-" * 50)
        
        try:
            from src.core.context_enhancement import ContextEnhancedSummarizer
            from src.core.dynamic_prompts import BusinessDataType, SummaryStyle
            
            # Initialize enhanced summarizer
            summarizer = ContextEnhancedSummarizer()
            
            # Test data
            test_data = {
                "period": "Q1 2025",
                "total_revenue": 1250000.75,
                "growth_rate": 18.5,
                "new_customers": 150,
                "customer_retention": 94.2
            }
            
            # Test WITH context
            start_time = time.time()
            enhanced_result = await summarizer.generate_enhanced_summary(
                business_data=test_data,
                data_type=BusinessDataType.SALES_SUMMARY,
                style=SummaryStyle.EXECUTIVE,
                include_context=True,
                max_words=120
            )
            enhanced_time = time.time() - start_time
            
            # Test WITHOUT context for comparison
            start_time = time.time()
            base_result = await summarizer.generate_enhanced_summary(
                business_data=test_data,
                data_type=BusinessDataType.SALES_SUMMARY,
                style=SummaryStyle.EXECUTIVE,
                include_context=False,
                max_words=120
            )
            base_time = time.time() - start_time
            
            details = {
                "enhanced_processing_time": enhanced_time,
                "base_processing_time": base_time,
                "context_overhead": enhanced_time - base_time,
                "enhanced_confidence": enhanced_result.confidence_score,
                "base_confidence": base_result.confidence_score,
                "historical_insights_count": len(enhanced_result.historical_insights),
                "recommendations_count": len(enhanced_result.recommendations),
                "context_sources": enhanced_result.context_sources
            }
            
            print(f"   Enhanced Time: {enhanced_time:.2f}s")
            print(f"   Base Time: {base_time:.2f}s")
            print(f"   Context Overhead: {enhanced_time - base_time:.2f}s")
            print(f"   Enhanced Confidence: {enhanced_result.confidence_score:.3f}")
            print(f"   Historical Insights: {len(enhanced_result.historical_insights)}")
            print(f"   Recommendations: {len(enhanced_result.recommendations)}")
            
            # Cleanup
            summarizer.cleanup()
            
            if (enhanced_result.context_enhanced and 
                len(enhanced_result.historical_insights) > 0 and
                len(enhanced_result.recommendations) > 0):
                self.log_test("Context Enhancement", "PASS", details)
                return True
            else:
                self.log_test("Context Enhancement", "FAIL", details, "Missing context features")
                return False
                
        except Exception as e:
            self.log_test("Context Enhancement", "FAIL", error=str(e))
            traceback.print_exc()
            return False
    
    async def test_4_production_pipeline(self):
        """Test 4: Production Pipeline"""
        print("\n🔍 Test 4: Production Pipeline")
        print("-" * 50)
        
        try:
            from src.core.production_pipeline import ProductionSummarizationPipeline, PipelineConfig, BusinessDataBatch
            from src.core.dynamic_prompts import BusinessDataType, SummaryStyle
            
            # Initialize pipeline
            config = PipelineConfig(
                batch_size=2,
                quality_threshold=0.7,
                output_directory="test_output",
                max_workers=2
            )
            
            pipeline = ProductionSummarizationPipeline(config)
            
            # Create test batch
            test_items = [
                {
                    "period": "Q1 2025",
                    "total_revenue": 1000000,
                    "growth_rate": 15.0,
                    "new_customers": 100
                },
                {
                    "period": "Q2 2025", 
                    "total_revenue": 1100000,
                    "growth_rate": 18.0,
                    "new_customers": 120
                }
            ]
            
            batch = BusinessDataBatch(
                batch_id="test_batch_001",
                data_items=test_items,
                data_type=BusinessDataType.SALES_SUMMARY,
                style=SummaryStyle.EXECUTIVE,
                processing_timestamp=datetime.now(),
                source_system="test_system"
            )
            
            # Process batch
            start_time = time.time()
            results = await pipeline.process_batch(batch)
            processing_time = time.time() - start_time
            
            # Get system health
            health = pipeline.get_system_health()
            
            details = {
                "batch_processing_time": processing_time,
                "successful_summaries": results.successful_items,
                "total_items": results.total_items,
                "average_confidence": results.average_confidence,
                "system_status": health["status"],
                "total_batches": health["metrics"]["total_batches"]
            }
            
            print(f"   Processing Time: {processing_time:.2f}s")
            print(f"   Success Rate: {results.successful_items}/{results.total_items}")
            print(f"   Average Confidence: {results.average_confidence:.3f}")
            print(f"   System Status: {health['status']}")
            
            # Cleanup
            pipeline.cleanup()
            
            if results.successful_items == results.total_items and results.average_confidence > 0.7:
                self.log_test("Production Pipeline", "PASS", details)
                return True
            else:
                self.log_test("Production Pipeline", "FAIL", details, "Low success rate or confidence")
                return False
                
        except Exception as e:
            self.log_test("Production Pipeline", "FAIL", error=str(e))
            traceback.print_exc()
            return False
    
    def test_5_fastapi_integration(self):
        """Test 5: FastAPI Integration (without starting server)"""
        print("\n🔍 Test 5: FastAPI Integration Structure")
        print("-" * 50)
        
        try:
            # Test if FastAPI integration module loads
            import sys
            sys.path.insert(0, str(current_dir / "app"))
            
            # Import check
            from src.api.fastapi_integration import app, SummarizationRequest, SummarizationResponse
            
            # Test request model
            test_request = SummarizationRequest(
                data_items=[{
                    "period": "Q1 2025",
                    "total_revenue": 1000000,
                    "growth_rate": 15.0
                }],
                data_type="sales_summary",
                style="executive",
                max_words=100
            )
            
            details = {
                "fastapi_app_loaded": True,
                "request_model_valid": True,
                "test_request_created": True,
                "endpoints_available": len(app.routes)
            }
            
            print(f"   FastAPI App: Loaded")
            print(f"   Request Model: Valid")
            print(f"   Available Routes: {len(app.routes)}")
            
            self.log_test("FastAPI Integration", "PASS", details)
            return True
            
        except Exception as e:
            self.log_test("FastAPI Integration", "FAIL", error=str(e))
            traceback.print_exc()
            return False
    
    def test_6_dynamic_prompts(self):
        """Test 6: Dynamic Prompts System"""
        print("\n🔍 Test 6: Dynamic Prompts System")
        print("-" * 50)
        
        try:
            from src.core.dynamic_prompts import DynamicPromptBuilder, BusinessDataType, SummaryStyle
            
            # Initialize prompt builder
            builder = DynamicPromptBuilder()
            
            # Test data
            test_data = {
                "period": "Q1 2025",
                "total_revenue": 1000000,
                "growth_rate": 15.0,
                "new_customers": 100
            }
            
            # Build prompts for different types
            sales_prompt = builder.build_prompt(
                business_data=test_data,
                data_type=BusinessDataType.SALES_SUMMARY,
                style=SummaryStyle.EXECUTIVE,
                max_words=100
            )
            
            financial_prompt = builder.build_prompt(
                business_data=test_data,
                data_type=BusinessDataType.FINANCIAL_SUMMARY,
                style=SummaryStyle.TECHNICAL,
                max_words=150
            )
            
            details = {
                "sales_prompt_length": len(sales_prompt),
                "financial_prompt_length": len(financial_prompt),
                "prompts_different": sales_prompt != financial_prompt,
                "contains_data": "1000000" in sales_prompt
            }
            
            print(f"   Sales Prompt: {len(sales_prompt)} chars")
            print(f"   Financial Prompt: {len(financial_prompt)} chars")
            print(f"   Prompts Different: {sales_prompt != financial_prompt}")
            print(f"   Contains Data: {'1000000' in sales_prompt}")
            
            if len(sales_prompt) > 100 and sales_prompt != financial_prompt:
                self.log_test("Dynamic Prompts", "PASS", details)
                return True
            else:
                self.log_test("Dynamic Prompts", "FAIL", details, "Prompts too short or identical")
                return False
                
        except Exception as e:
            self.log_test("Dynamic Prompts", "FAIL", error=str(e))
            traceback.print_exc()
            return False
    
    def test_7_sample_data_integration(self):
        """Test 7: Sample Data Integration"""
        print("\n🔍 Test 7: Sample Data Integration")
        print("-" * 50)
        
        try:
            # Check if sample_data_gen directory exists in project root
            sample_data_path = current_dir.parent / "sample_data_gen"
            
            if sample_data_path.exists():
                print(f"   Sample Data Path: {sample_data_path}")
                
                # List contents
                contents = list(sample_data_path.iterdir())
                py_files = [f for f in contents if f.suffix == '.py']
                
                details = {
                    "sample_data_path_exists": True,
                    "total_files": len(contents),
                    "python_files": len(py_files),
                    "files": [f.name for f in contents[:10]]  # First 10 files
                }
                
                print(f"   Total Files: {len(contents)}")
                print(f"   Python Files: {len(py_files)}")
                
                self.log_test("Sample Data Integration", "PASS", details)
                return True
            else:
                details = {"sample_data_path_exists": False}
                self.log_test("Sample Data Integration", "WARN", details, "sample_data_gen directory not found")
                return False
                
        except Exception as e:
            self.log_test("Sample Data Integration", "FAIL", error=str(e))
            return False
    
    def generate_final_report(self):
        """Generate final test report"""
        print("\n" + "="*60)
        print("🎯 NAJA Phase 4 - Comprehensive Test Results")
        print("="*60)
        
        # Summary statistics
        success_rate = (self.passed_tests / self.total_tests) * 100 if self.total_tests > 0 else 0
        
        self.test_results["summary"] = {
            "total_tests": self.total_tests,
            "passed_tests": self.passed_tests,
            "failed_tests": self.failed_tests,
            "success_rate": round(success_rate, 1),
            "end_time": datetime.now().isoformat()
        }
        
        print(f"📊 Total Tests: {self.total_tests}")
        print(f"✅ Passed: {self.passed_tests}")
        print(f"❌ Failed: {self.failed_tests}")
        print(f"🎯 Success Rate: {success_rate:.1f}%")
        
        # Status determination
        if success_rate >= 90:
            status = "🟢 EXCELLENT"
        elif success_rate >= 75:
            status = "🟡 GOOD"
        elif success_rate >= 50:
            status = "🟠 NEEDS IMPROVEMENT"
        else:
            status = "🔴 CRITICAL ISSUES"
        
        print(f"\n🏆 Overall Status: {status}")
        
        # Save detailed report
        report_file = current_dir / "naja_test_report.json"
        with open(report_file, "w", encoding="utf-8") as f:
            json.dump(self.test_results, f, indent=2, ensure_ascii=False)
        
        print(f"\n💾 Detailed report saved: {report_file}")
        
        # Recommendations
        print(f"\n💡 Recommendations:")
        if self.failed_tests == 0:
            print("   ✅ System is ready for production use!")
        else:
            print(f"   🔧 Review {self.failed_tests} failed test(s)")
            print("   📋 Check error details in the report")
            print("   🚀 Fix issues before production deployment")
        
        return success_rate >= 75
    
    async def run_all_tests(self):
        """Run all tests in sequence"""
        print("🚀 Starting NAJA Phase 4 Comprehensive Test Suite")
        print("="*60)
        
        # Run tests in order
        tests = [
            ("GPU Detection", self.test_1_gpu_detection),
            ("Phi-3.5-Mini Integration", self.test_2_phi35_integration),
            ("Context Enhancement", self.test_3_context_enhancement),
            ("Production Pipeline", self.test_4_production_pipeline),
            ("FastAPI Integration", self.test_5_fastapi_integration),
            ("Dynamic Prompts", self.test_6_dynamic_prompts),
            ("Sample Data Integration", self.test_7_sample_data_integration)
        ]
        
        for test_name, test_func in tests:
            try:
                if asyncio.iscoroutinefunction(test_func):
                    await test_func()
                else:
                    test_func()
            except Exception as e:
                self.log_test(test_name, "FAIL", error=f"Unexpected error: {str(e)}")
            
            # Small delay between tests
            await asyncio.sleep(0.5)
        
        # Generate final report
        return self.generate_final_report()

async def main():
    """Main test execution"""
    tester = NAJAComprehensiveTest()
    success = await tester.run_all_tests()
    
    if success:
        print("\n🎉 NAJA Phase 4 system is ready!")
        return 0
    else:
        print("\n⚠️  Issues detected - review test report")
        return 1

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
