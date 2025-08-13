"""
NAJA Phase 6: API Client for Testing Production Endpoints
========================================================

Client library for testing and interacting with the NAJA Production API.
"""

import httpx
import asyncio
import json
from typing import List, Dict, Any, Optional
from datetime import datetime
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class NajaAPIClient:
    """Client for NAJA Production API"""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        """Initialize API client"""
        self.base_url = base_url
        self.client = httpx.AsyncClient(timeout=30.0)
        logger.info(f"🌐 NAJA API Client initialized for {base_url}")
    
    async def health_check(self) -> Dict[str, Any]:
        """Check API health status"""
        try:
            response = await self.client.get(f"{self.base_url}/health")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"❌ Health check failed: {e}")
            raise
    
    async def get_stats(self) -> Dict[str, Any]:
        """Get system statistics"""
        try:
            response = await self.client.get(f"{self.base_url}/stats")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"❌ Stats request failed: {e}")
            raise
    
    async def generate_summary(
        self,
        data_context: str,
        focus_areas: List[str],
        summary_type: str = "comprehensive",
        target_audience: str = "executives",
        include_recommendations: bool = True,
        max_length: int = 500
    ) -> Dict[str, Any]:
        """Generate executive summary"""
        
        request_data = {
            "data_context": data_context,
            "focus_areas": focus_areas,
            "summary_type": summary_type,
            "target_audience": target_audience,
            "include_recommendations": include_recommendations,
            "max_length": max_length
        }
        
        try:
            logger.info(f"📊 Requesting {summary_type} summary for {target_audience}")
            response = await self.client.post(
                f"{self.base_url}/generate-summary",
                json=request_data
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"❌ Summary generation failed: {e}")
            raise
    
    async def batch_generate_summaries(self, requests: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Generate multiple summaries in batch"""
        
        try:
            logger.info(f"📦 Requesting batch of {len(requests)} summaries")
            response = await self.client.post(
                f"{self.base_url}/batch-generate",
                json=requests
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"❌ Batch generation failed: {e}")
            raise
    
    async def search_context(
        self,
        query: str,
        search_type: str = "comprehensive",
        limit: int = 5
    ) -> Dict[str, Any]:
        """Search business context"""
        
        try:
            response = await self.client.get(
                f"{self.base_url}/context/search",
                params={
                    "query": query,
                    "search_type": search_type,
                    "limit": limit
                }
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"❌ Context search failed: {e}")
            raise
    
    async def close(self):
        """Close client connection"""
        await self.client.aclose()
        logger.info("🔒 API client closed")


async def test_naja_api():
    """Comprehensive test of NAJA Production API"""
    
    logger.info("🧪 NAJA PHASE 6: Production API Test")
    logger.info("=" * 60)
    
    client = NajaAPIClient()
    
    try:
        # Test 1: Health Check
        logger.info("\n🔍 TEST 1: Health Check")
        logger.info("-" * 30)
        
        health = await client.health_check()
        logger.info(f"   Status: {health['status']}")
        logger.info(f"   Version: {health['version']}")
        logger.info(f"   RAG System: {health['system_status']['rag_system']}")
        
        # Test 2: System Stats
        logger.info("\n📊 TEST 2: System Statistics")
        logger.info("-" * 30)
        
        stats = await client.get_stats()
        logger.info(f"   Total Requests: {stats['total_requests']}")
        logger.info(f"   Context Chunks: {stats['context_chunks_indexed']}")
        logger.info(f"   Uptime: {stats['system_uptime']}")
        
        # Test 3: Generate Financial Summary
        logger.info("\n💰 TEST 3: Financial Summary Generation")
        logger.info("-" * 30)
        
        financial_data = """
        Q4 2024 Financial Performance:
        - Revenue: $18.7M (+25% YoY, +12% QoQ)
        - Gross Profit: $13.2M (70.6% margin, +3.1% YoY)
        - EBITDA: $4.1M (21.9% margin, +38% YoY)
        - Net Income: $2.8M (15.0% margin, +52% YoY)
        - Free Cash Flow: $3.5M (+45% YoY)
        - Cash Position: $9.2M (+28% QoQ)
        """
        
        financial_summary = await client.generate_summary(
            data_context=financial_data,
            focus_areas=["financial_performance", "profitability"],
            summary_type="financial",
            target_audience="board",
            max_length=300
        )
        
        logger.info(f"   Summary ID: {financial_summary['request_id']}")
        logger.info(f"   Word Count: {financial_summary['metadata']['word_count']}")
        logger.info(f"   Context Used: {financial_summary['metadata']['context_used']}")
        logger.info(f"   Summary Preview: {financial_summary['summary'][:100]}...")
        
        # Test 4: Generate Operational Summary
        logger.info("\n⚙️  TEST 4: Operational Summary Generation")
        logger.info("-" * 30)
        
        operational_data = """
        Q4 2024 Operational Metrics:
        - Customer Base: 3,200 active customers (+450 net new, +16% QoQ)
        - Customer Acquisition Cost: $245 (improved from $285)
        - Customer Lifetime Value: $3,150 (LTV/CAC ratio: 12.9:1)
        - Monthly Churn Rate: 3.8% (improved from 4.2%)
        - Net Promoter Score: 72 (+5 points QoQ)
        - Support Satisfaction: 94% (+3% QoQ)
        """
        
        operational_summary = await client.generate_summary(
            data_context=operational_data,
            focus_areas=["customer_metrics", "operational_efficiency"],
            summary_type="operational",
            target_audience="executives",
            max_length=350
        )
        
        logger.info(f"   Summary ID: {operational_summary['request_id']}")
        logger.info(f"   Word Count: {operational_summary['metadata']['word_count']}")
        logger.info(f"   Context Used: {operational_summary['metadata']['context_used']}")
        logger.info(f"   Summary Preview: {operational_summary['summary'][:100]}...")
        
        # Test 5: Context Search
        logger.info("\n🔍 TEST 5: Context Search")
        logger.info("-" * 30)
        
        search_results = await client.search_context(
            query="financial reporting best practices",
            search_type="guidelines",
            limit=3
        )
        
        logger.info(f"   Query: {search_results['query']}")
        logger.info(f"   Results Found: {search_results['total_results']}")
        for i, result in enumerate(search_results['results'][:2], 1):
            logger.info(f"   {i}. {result['source_file']} (score: {result['score']:.2f})")
        
        # Test 6: Batch Generation
        logger.info("\n📦 TEST 6: Batch Summary Generation")
        logger.info("-" * 30)
        
        batch_requests = [
            {
                "data_context": "Q4 sales data: Revenue $5M, 200 deals closed",
                "focus_areas": ["sales_performance"],
                "summary_type": "operational",
                "target_audience": "sales_team",
                "max_length": 200
            },
            {
                "data_context": "Q4 customer data: 95% satisfaction, 2.1% churn",
                "focus_areas": ["customer_metrics"],
                "summary_type": "operational", 
                "target_audience": "customer_success",
                "max_length": 200
            }
        ]
        
        batch_results = await client.batch_generate_summaries(batch_requests)
        
        logger.info(f"   Batch Size: {len(batch_requests)}")
        logger.info(f"   Results Generated: {len(batch_results)}")
        for i, result in enumerate(batch_results, 1):
            logger.info(f"   {i}. {result['request_id']} - {result['metadata']['word_count']} words")
        
        # Final Results
        logger.info("\n" + "=" * 60)
        logger.info("🎉 NAJA PHASE 6: API TEST RESULTS")
        logger.info("=" * 60)
        
        tests_passed = 6  # All tests completed successfully
        logger.info(f"✅ Tests Passed: {tests_passed}/6")
        logger.info(f"📈 Success Rate: 100%")
        
        logger.info("\n🎯 API ENDPOINTS TESTED:")
        logger.info("   ✅ /health - Health check")
        logger.info("   ✅ /stats - System statistics")
        logger.info("   ✅ /generate-summary - Single summary generation")
        logger.info("   ✅ /batch-generate - Batch summary generation")
        logger.info("   ✅ /context/search - Context search")
        
        logger.info("\n🏆 PHASE 6 PRODUCTION API: SUCCESS!")
        logger.info("🚀 NAJA system ready for enterprise deployment!")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ API test failed: {e}")
        return False
    
    finally:
        await client.close()


if __name__ == "__main__":
    asyncio.run(test_naja_api())
