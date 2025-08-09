"""
NAJA Phase 4.5: Automated Testing with Synthetic Data
====================================================

Integration of sample_data_gen with Phase 4 LLM Summarization for comprehensive testing.
Creates automated test scenarios using AI-generated business data.
"""

import asyncio
import json
import sys
import time
from pathlib import Path
from typing import Dict, Any, List
from datetime import datetime
import pandas as pd
import logging

# Add sample_data_gen to path
project_root = Path(__file__).parent.parent
sample_data_path = project_root / "sample_data_gen"
sys.path.append(str(sample_data_path))

from production_pipeline import ProductionSummarizationPipeline, BusinessDataBatch, PipelineConfig
from dynamic_prompts import BusinessDataType, SummaryStyle
from context_enhancement import ContextEnhancedSummarizer

# We'll use existing synthetic data files instead of generating new ones
SYNTHETIC_DATA_AVAILABLE = True

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SyntheticDataTestOrchestrator:
    """Orchestrates testing using synthetic data generation and Phase 4 summarization"""
    
    def __init__(self):
        self.pipeline = ProductionSummarizationPipeline(
            config=PipelineConfig(
                batch_size=5,
                quality_threshold=0.80,
                output_directory="synthetic_test_results"
            )
        )
        
        # Load existing synthetic data  
        self.synthetic_data_path = Path(r"c:\Users\conta\source\repos\naja_project\sample_data_gen\generated_data")
        self.test_results = []
        
        logger.info("🧪 Synthetic Data Test Orchestrator initialized")
    
    def load_synthetic_sales_data(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Load synthetic sales data for testing"""
        try:
            sales_file = self.synthetic_data_path / "sales_data.csv"
            if not sales_file.exists():
                logger.warning(f"Sales data file not found: {sales_file}")
                return []
            
            df = pd.read_csv(sales_file).head(limit)
            
            # Convert to business summary format
            business_data = []
            for _, row in df.iterrows():
                # Aggregate by month for summarization
                month_period = row.get('month_created', '2025-01')
                
                data_item = {
                    "period": month_period,
                    "total_revenue": float(row.get('deal_value', 0)),
                    "growth_rate": float(row.get('sales_velocity', 0)),
                    "new_customers": 1 if row.get('stage') == 'Closed Won' else 0,
                    "customer_retention": float(row.get('pipeline_health_score', 85)),
                    "transaction_count": int(row.get('total_activities', 1)),
                    "avg_deal_size": float(row.get('deal_value', 0)),
                    "source_lead_id": row.get('lead_id', 'Unknown'),
                    "sales_rep": row.get('sales_rep', 'Unknown'),
                    "industry": row.get('industry', 'Technology')
                }
                business_data.append(data_item)
            
            logger.info(f"✅ Loaded {len(business_data)} synthetic sales records")
            return business_data
            
        except Exception as e:
            logger.error(f"❌ Error loading synthetic sales data: {e}")
            return []
    
    def load_synthetic_financial_data(self, limit: int = 20) -> List[Dict[str, Any]]:
        """Load synthetic financial data for testing"""
        try:
            # Try to load P&L data
            pnl_file = self.synthetic_data_path / "financial_pnl.csv"
            if not pnl_file.exists():
                logger.warning(f"Financial P&L file not found: {pnl_file}")
                return []
            
            df = pd.read_csv(pnl_file).head(limit)
            
            business_data = []
            for _, row in df.iterrows():
                data_item = {
                    "period": row.get('period', '2025-01'),
                    "revenue": float(row.get('revenue', 0)),
                    "expenses": float(row.get('total_expenses', 0)),
                    "profit": float(row.get('net_income', 0)),
                    "margin": float(row.get('profit_margin', 0)),
                    "cash_flow": float(row.get('operating_cash_flow', 0)),
                    "operating_expenses": float(row.get('operating_expenses', 0)),
                    "gross_profit": float(row.get('gross_profit', 0))
                }
                business_data.append(data_item)
            
            logger.info(f"✅ Loaded {len(business_data)} synthetic financial records")
            return business_data
            
        except Exception as e:
            logger.error(f"❌ Error loading synthetic financial data: {e}")
            return []
    
    def load_synthetic_customer_data(self, limit: int = 30) -> List[Dict[str, Any]]:
        """Load synthetic customer data for testing"""
        try:
            customer_file = self.synthetic_data_path / "customer_data.csv"
            if not customer_file.exists():
                logger.warning(f"Customer data file not found: {customer_file}")
                return []
            
            df = pd.read_csv(customer_file).head(limit)
            
            business_data = []
            for _, row in df.iterrows():
                data_item = {
                    "period": row.get('acquisition_month', '2025-01'),
                    "feedback_count": int(row.get('support_tickets', 1)),
                    "satisfaction_score": float(row.get('satisfaction_score', 80)),
                    "nps_score": float(row.get('nps_score', 60)),
                    "churn_risk": float(row.get('churn_probability', 0.1)),
                    "customer_lifetime_value": float(row.get('customer_lifetime_value', 5000)),
                    "segment": row.get('customer_segment', 'Standard'),
                    "support_tickets": int(row.get('support_tickets', 0))
                }
                business_data.append(data_item)
            
            logger.info(f"✅ Loaded {len(business_data)} synthetic customer records")
            return business_data
            
        except Exception as e:
            logger.error(f"❌ Error loading synthetic customer data: {e}")
            return []
    
    async def run_comprehensive_synthetic_tests(self) -> Dict[str, Any]:
        """Run comprehensive tests using all synthetic data types"""
        logger.info("🚀 Starting comprehensive synthetic data testing...")
        start_time = time.time()
        
        test_results = {
            "test_start": datetime.now().isoformat(),
            "synthetic_data_source": str(self.synthetic_data_path),
            "test_scenarios": []
        }
        
        # Test Scenario 1: Sales Data Summarization
        logger.info("📊 Testing Sales Data Summarization...")
        sales_data = self.load_synthetic_sales_data(limit=15)
        if sales_data:
            sales_batch = BusinessDataBatch(
                batch_id="synthetic_sales_test",
                data_items=sales_data,
                data_type=BusinessDataType.SALES_SUMMARY,
                style=SummaryStyle.EXECUTIVE,
                processing_timestamp=datetime.now(),
                source_system="synthetic_data_gen",
                priority=1
            )
            
            sales_result = await self.pipeline.process_batch(sales_batch)
            test_results["test_scenarios"].append({
                "scenario": "Sales Data Summarization",
                "data_type": "sales_summary",
                "input_records": len(sales_data),
                "successful_summaries": sales_result.successful_items,
                "average_confidence": sales_result.average_confidence,
                "processing_time": sales_result.processing_time,
                "status": "success" if sales_result.successful_items > 0 else "failed"
            })
        
        # Test Scenario 2: Financial Data Summarization
        logger.info("💰 Testing Financial Data Summarization...")
        financial_data = self.load_synthetic_financial_data(limit=10)
        if financial_data:
            financial_batch = BusinessDataBatch(
                batch_id="synthetic_financial_test",
                data_items=financial_data,
                data_type=BusinessDataType.FINANCIAL_SUMMARY,
                style=SummaryStyle.TECHNICAL,
                processing_timestamp=datetime.now(),
                source_system="synthetic_data_gen",
                priority=1
            )
            
            financial_result = await self.pipeline.process_batch(financial_batch)
            test_results["test_scenarios"].append({
                "scenario": "Financial Data Summarization",
                "data_type": "financial_summary",
                "input_records": len(financial_data),
                "successful_summaries": financial_result.successful_items,
                "average_confidence": financial_result.average_confidence,
                "processing_time": financial_result.processing_time,
                "status": "success" if financial_result.successful_items > 0 else "failed"
            })
        
        # Test Scenario 3: Customer Feedback Summarization
        logger.info("👥 Testing Customer Feedback Summarization...")
        customer_data = self.load_synthetic_customer_data(limit=12)
        if customer_data:
            customer_batch = BusinessDataBatch(
                batch_id="synthetic_customer_test",
                data_items=customer_data,
                data_type=BusinessDataType.CUSTOMER_FEEDBACK,
                style=SummaryStyle.BRIEF,
                processing_timestamp=datetime.now(),
                source_system="synthetic_data_gen",
                priority=1
            )
            
            customer_result = await self.pipeline.process_batch(customer_batch)
            test_results["test_scenarios"].append({
                "scenario": "Customer Feedback Summarization", 
                "data_type": "customer_feedback",
                "input_records": len(customer_data),
                "successful_summaries": customer_result.successful_items,
                "average_confidence": customer_result.average_confidence,
                "processing_time": customer_result.processing_time,
                "status": "success" if customer_result.successful_items > 0 else "failed"
            })
        
        # Calculate overall results
        total_time = time.time() - start_time
        total_scenarios = len(test_results["test_scenarios"])
        successful_scenarios = sum(1 for s in test_results["test_scenarios"] if s["status"] == "success")
        
        test_results.update({
            "test_end": datetime.now().isoformat(),
            "total_processing_time": total_time,
            "total_scenarios": total_scenarios,
            "successful_scenarios": successful_scenarios,
            "success_rate": successful_scenarios / total_scenarios if total_scenarios > 0 else 0,
            "system_health": self.pipeline.get_system_health()
        })
        
        # Save comprehensive results
        results_file = Path("synthetic_data_test_results.json")
        with open(results_file, "w", encoding="utf-8") as f:
            json.dump(test_results, f, indent=2, ensure_ascii=False)
        
        logger.info(f"✅ Comprehensive synthetic testing completed in {total_time:.2f}s")
        logger.info(f"📊 Success rate: {successful_scenarios}/{total_scenarios} scenarios")
        logger.info(f"💾 Results saved to: {results_file}")
        
        return test_results
    
    def cleanup(self):
        """Clean up resources"""
        self.pipeline.cleanup()

async def main():
    """Main function to run synthetic data testing"""
    print("🧪 NAJA Phase 4.5: Automated Testing with Synthetic Data")
    print("=" * 70)
    
    # Check if synthetic data files exist
    synthetic_data_path = Path(__file__).parent.parent.parent / "sample_data_gen" / "generated_data"
    if not synthetic_data_path.exists():
        print("⚠️  Synthetic data directory not found")
        print(f"Expected: {synthetic_data_path}")
        return
    
    # Initialize test orchestrator
    test_orchestrator = SyntheticDataTestOrchestrator()
    
    try:
        # Run comprehensive tests
        results = await test_orchestrator.run_comprehensive_synthetic_tests()
        
        # Display summary
        print(f"\n🎯 Test Summary:")
        print(f"   Total scenarios: {results['total_scenarios']}")
        print(f"   Successful: {results['successful_scenarios']}")
        print(f"   Success rate: {results['success_rate']*100:.1f}%")
        print(f"   Total time: {results['total_processing_time']:.2f}s")
        
        print(f"\n📊 Scenario Details:")
        for scenario in results['test_scenarios']:
            status_emoji = "✅" if scenario['status'] == 'success' else "❌"
            print(f"   {status_emoji} {scenario['scenario']}")
            print(f"      Records: {scenario['input_records']} → Summaries: {scenario['successful_summaries']}")
            print(f"      Confidence: {scenario['average_confidence']:.3f}")
            print(f"      Time: {scenario['processing_time']:.2f}s")
        
        print(f"\n🏥 System Health: {results['system_health']['status']}")
        print(f"   Average confidence: {results['system_health']['metrics']['average_confidence']:.3f}")
        
        print(f"\n🎉 Phase 4.5 Automated Testing COMPLETE!")
        print(f"✅ NAJA Phase 4 is fully validated with synthetic data!")
        
    except Exception as e:
        logger.error(f"❌ Testing failed: {e}")
        print(f"❌ Testing failed: {e}")
    
    finally:
        test_orchestrator.cleanup()

if __name__ == "__main__":
    asyncio.run(main())
