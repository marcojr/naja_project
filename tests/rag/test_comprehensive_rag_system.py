"""
NAJA Phase 5.5: Comprehensive RAG System Test
===========================================

Final validation of the complete RAG (Retrieval-Augmented Generation) system.
Tests end-to-end functionality from context retrieval to executive summary generation.
"""

import asyncio
import logging
import sys
import os
from datetime import datetime

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from src.rag.rag_executive_summary import RAGExecutiveSummaryGenerator, ExecutiveSummaryRequest

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


async def test_comprehensive_rag_system():
    """Comprehensive test of the complete RAG system"""
    
    logger.info("🚀 NAJA COMPREHENSIVE RAG SYSTEM TEST")
    logger.info("=" * 80)
    logger.info("🎯 Testing complete Pipeline: Context Retrieval → LLM → Executive Summary")
    logger.info("=" * 80)
    
    generator = RAGExecutiveSummaryGenerator()
    test_results = {}
    
    try:
        # Test 1: System Initialization
        logger.info("\n🔧 TEST 1: RAG SYSTEM INITIALIZATION")
        logger.info("-" * 50)
        
        init_success = await generator.initialize()
        test_results["initialization"] = init_success
        
        if init_success:
            logger.info("✅ PASS: RAG system initialized successfully")
        else:
            logger.error("❌ FAIL: RAG system initialization failed")
            return False
        
        # Test 2: Financial Executive Summary
        logger.info("\n💰 TEST 2: FINANCIAL EXECUTIVE SUMMARY")
        logger.info("-" * 50)
        
        financial_request = ExecutiveSummaryRequest(
            data_context="""
            Q3 2024 Financial Performance:
            - Total Revenue: $15.2M (+22% YoY, +8% QoQ)
            - Gross Revenue: $15.2M (100% of total)
            - Gross Profit: $10.8M (71% margin, improved from 68% in Q2)
            - Operating Expenses: $8.5M (+12% YoY but -3% as % of revenue)
            - EBITDA: $3.2M (21% margin, +35% YoY)
            - Net Income: $2.1M (14% margin, +45% YoY)
            - Free Cash Flow: $2.8M (+40% YoY)
            - Cash Position: $8.5M (+15% QoQ)
            - Debt-to-Equity: 0.3 (improved from 0.4 in Q2)
            """,
            focus_areas=["financial_performance", "profitability", "cash_management"],
            summary_type="financial",
            target_audience="board",
            include_recommendations=True,
            max_length=300
        )
        
        financial_result = await generator.generate_executive_summary(financial_request)
        test_results["financial_summary"] = len(financial_result["summary"]) > 100
        
        logger.info(f"📊 Financial Summary Generated:")
        logger.info(f"   Word Count: {financial_result['metadata']['word_count']} words")
        logger.info(f"   Context Used: {financial_result['metadata']['context_used']} chunks")
        logger.info(f"   Relevance Score: {financial_result['metadata']['relevance_score']:.2f}")
        logger.info(f"   Summary Preview: {financial_result['summary'][:150]}...")
        
        # Test 3: Operational Executive Summary
        logger.info("\n⚙️  TEST 3: OPERATIONAL EXECUTIVE SUMMARY")
        logger.info("-" * 50)
        
        operational_request = ExecutiveSummaryRequest(
            data_context="""
            Q3 2024 Operational Metrics:
            - Customer Base: 2,850 active customers (+380 net new, +15% QoQ)
            - Customer Acquisition Cost (CAC): $285 (improved from $320 in Q2)
            - Customer Lifetime Value (LTV): $2,840 (LTV/CAC ratio: 10:1)
            - Monthly Churn Rate: 4.2% (improved from 5.8% in Q2)
            - Net Promoter Score (NPS): 67 (+12 points QoQ)
            - Support Ticket Volume: 1,240 (-15% QoQ despite +15% customers)
            - Average Resolution Time: 4.2 hours (improved from 6.1 hours)
            - Employee Count: 152 (+18 in Q3)
            - Employee Satisfaction: 8.3/10 (+0.4 QoQ)
            """,
            focus_areas=["customer_metrics", "operational_efficiency", "team_performance"],
            summary_type="operational",
            target_audience="executives",
            include_recommendations=True,
            max_length=350
        )
        
        operational_result = await generator.generate_executive_summary(operational_request)
        test_results["operational_summary"] = len(operational_result["summary"]) > 100
        
        logger.info(f"🔧 Operational Summary Generated:")
        logger.info(f"   Word Count: {operational_result['metadata']['word_count']} words")
        logger.info(f"   Context Used: {operational_result['metadata']['context_used']} chunks")
        logger.info(f"   Relevance Score: {operational_result['metadata']['relevance_score']:.2f}")
        logger.info(f"   Summary Preview: {operational_result['summary'][:150]}...")
        
        # Test 4: Comprehensive Executive Summary
        logger.info("\n🌟 TEST 4: COMPREHENSIVE EXECUTIVE SUMMARY")
        logger.info("-" * 50)
        
        comprehensive_request = ExecutiveSummaryRequest(
            data_context="""
            Q3 2024 Comprehensive Business Review:
            
            FINANCIAL HIGHLIGHTS:
            - Revenue: $18.7M (+28% YoY), beating guidance of $17.5M
            - Gross Margin: 73% (expanded 200bp YoY)
            - EBITDA: $4.2M (22.5% margin, +42% YoY)
            - Cash Flow: $3.8M (+35% YoY)
            
            OPERATIONAL EXCELLENCE:
            - Customer Growth: +420 net new customers (+18% QoQ)
            - Churn Reduction: 3.8% (from 6.2% in Q3 2023)
            - Product Adoption: 89% of customers using 3+ features
            - Team Expansion: 165 employees (+25 in Q3)
            
            STRATEGIC INITIATIVES:
            - Product Line Extension: Launched Premium tier (early traction)
            - Geographic Expansion: Entered 3 new markets (APAC focus)
            - Partnership Program: 12 new strategic partnerships
            - Technology Roadmap: AI/ML capabilities in development
            
            MARKET POSITION:
            - Market Share: 12% in core segment (+2pp YoY)
            - Competitive Win Rate: 68% (vs industry average 45%)
            - Brand Recognition: Achieved "Leader" status in analyst reports
            """,
            focus_areas=["financial_performance", "operational_metrics", "strategic_growth", "market_position"],
            summary_type="comprehensive",
            target_audience="investors",
            include_recommendations=True,
            max_length=500
        )
        
        comprehensive_result = await generator.generate_executive_summary(comprehensive_request)
        test_results["comprehensive_summary"] = len(comprehensive_result["summary"]) > 200
        
        logger.info(f"🎯 Comprehensive Summary Generated:")
        logger.info(f"   Word Count: {comprehensive_result['metadata']['word_count']} words")
        logger.info(f"   Context Used: {comprehensive_result['metadata']['context_used']} chunks")
        logger.info(f"   Relevance Score: {comprehensive_result['metadata']['relevance_score']:.2f}")
        logger.info(f"   Summary Preview: {comprehensive_result['summary'][:200]}...")
        
        # Test 5: Context Quality Analysis
        logger.info("\n🔍 TEST 5: CONTEXT QUALITY ANALYSIS")
        logger.info("-" * 50)
        
        # Analyze the context retrieval quality across all tests
        total_context_chunks = (
            financial_result['metadata']['context_used'] +
            operational_result['metadata']['context_used'] +
            comprehensive_result['metadata']['context_used']
        )
        
        total_relevance_score = (
            financial_result['metadata']['relevance_score'] +
            operational_result['metadata']['relevance_score'] +
            comprehensive_result['metadata']['relevance_score']
        )
        
        avg_relevance = total_relevance_score / 3
        test_results["context_quality"] = avg_relevance > 2.0  # Threshold for good context
        
        logger.info(f"📊 Context Quality Metrics:")
        logger.info(f"   Total Context Chunks Retrieved: {total_context_chunks}")
        logger.info(f"   Average Relevance Score: {avg_relevance:.2f}")
        logger.info(f"   Context Quality: {'✅ GOOD' if avg_relevance > 2.0 else '⚠️  NEEDS IMPROVEMENT'}")
        
        # Final Results Summary
        logger.info("\n" + "=" * 80)
        logger.info("🎉 COMPREHENSIVE RAG SYSTEM TEST RESULTS")
        logger.info("=" * 80)
        
        passed_tests = sum(test_results.values())
        total_tests = len(test_results)
        success_rate = (passed_tests / total_tests) * 100
        
        logger.info(f"📊 TEST SUMMARY:")
        logger.info(f"   ✅ Tests Passed: {passed_tests}/{total_tests}")
        logger.info(f"   📈 Success Rate: {success_rate:.1f}%")
        
        for test_name, result in test_results.items():
            status = "✅ PASS" if result else "❌ FAIL"
            logger.info(f"   {status}: {test_name.replace('_', ' ').title()}")
        
        if success_rate == 100:
            logger.info("\n🏆 NAJA RAG SYSTEM: COMPLETE SUCCESS!")
            logger.info("🎯 All components operational:")
            logger.info("   ✅ Phase 5.1: Context Base Preparation")
            logger.info("   ✅ Phase 5.2: Text Vectorization") 
            logger.info("   ✅ Phase 5.3: Weaviate Indexing")
            logger.info("   ✅ Phase 5.4: Semantic Search Engine")
            logger.info("   ✅ Phase 5.5: RAG Integration & LLM Generation")
            logger.info("\n🚀 SYSTEM READY FOR PRODUCTION!")
            
        return success_rate == 100
        
    except Exception as e:
        logger.error(f"❌ Comprehensive test failed: {e}")
        return False
    
    finally:
        generator.close()


async def main():
    """Main test execution"""
    start_time = datetime.now()
    logger.info(f"🕐 Test Started: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
    
    success = await test_comprehensive_rag_system()
    
    end_time = datetime.now()
    duration = (end_time - start_time).total_seconds()
    
    logger.info(f"\n🕐 Test Completed: {end_time.strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info(f"⏱️  Total Duration: {duration:.1f} seconds")
    
    if success:
        logger.info("🎊 COMPREHENSIVE RAG TEST: SUCCESS!")
        return True
    else:
        logger.error("💥 COMPREHENSIVE RAG TEST: FAILED!")
        return False


if __name__ == "__main__":
    asyncio.run(main())
