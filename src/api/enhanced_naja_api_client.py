"""
NAJA Phase 6.1: Enhanced API Client with Multi-LLM Testing
=========================================================

Test client for the Enhanced RAG API with Multi-LLM support.
Demonstrates model selection, comparison, and error handling.
"""

import asyncio
import aiohttp
import json
import logging
from typing import Dict, Any, List
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class EnhancedNAJAClient:
    """Enhanced NAJA API Client with Multi-LLM support"""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        """Initialize Enhanced NAJA client"""
        self.base_url = base_url
        self.session = None
        logger.info(f"🚀 Enhanced NAJA Client initialized: {base_url}")
    
    async def __aenter__(self):
        """Async context manager entry"""
        self.session = aiohttp.ClientSession()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        if self.session:
            await self.session.close()
    
    async def health_check(self) -> Dict[str, Any]:
        """Check Enhanced API health and model availability"""
        try:
            async with self.session.get(f"{self.base_url}/health") as response:
                if response.status == 200:
                    result = await response.json()
                    logger.info("✅ Enhanced API is healthy")
                    logger.info(f"   Available models: {result['model_count']}")
                    return result
                else:
                    logger.error(f"❌ Health check failed: {response.status}")
                    return {"status": "unhealthy", "error": f"HTTP {response.status}"}
        except Exception as e:
            logger.error(f"❌ Health check exception: {e}")
            return {"status": "error", "error": str(e)}
    
    async def get_model_info(self) -> Dict[str, Any]:
        """Get detailed information about available models"""
        try:
            async with self.session.get(f"{self.base_url}/models") as response:
                if response.status == 200:
                    result = await response.json()
                    logger.info("📋 Model information retrieved")
                    logger.info(f"   Total available: {result['total_available']}")
                    
                    for model_key, details in result['model_details'].items():
                        status = "✅" if details['available'] else "❌"
                        cost = details['cost']
                        quality = details['quality_estimate']
                        logger.info(f"   {status} {details['name']}: {cost}, Quality: {quality:.1f}/10")
                    
                    return result
                else:
                    logger.error(f"❌ Model info failed: {response.status}")
                    return {}
        except Exception as e:
            logger.error(f"❌ Model info exception: {e}")
            return {}
    
    async def generate_summary(
        self, 
        data_context: str,
        focus_areas: List[str],
        model: str = "all",
        summary_type: str = "comprehensive",
        target_audience: str = "executives"
    ) -> Dict[str, Any]:
        """Generate executive summary with specified model(s)"""
        
        request_data = {
            "data_context": data_context,
            "focus_areas": focus_areas,
            "summary_type": summary_type,
            "target_audience": target_audience,
            "model": model,
            "include_comparison": True,
            "include_recommendations": True,
            "max_length": 500
        }
        
        logger.info(f"🎯 Generating summary with model: {model}")
        logger.info(f"   Focus: {', '.join(focus_areas)}")
        logger.info(f"   Audience: {target_audience}")
        
        try:
            async with self.session.post(
                f"{self.base_url}/generate-summary",
                json=request_data,
                headers={"Content-Type": "application/json"}
            ) as response:
                
                if response.status == 200:
                    result = await response.json()
                    logger.info(f"✅ Summary generated successfully")
                    logger.info(f"   Type: {result['type']}")
                    logger.info(f"   Request ID: {result['request_id']}")
                    
                    if result['type'] == 'comparative_analysis':
                        analysis = result['analysis']
                        logger.info(f"   Models tested: {analysis['models_tested']}")
                        logger.info(f"   Best model: {analysis['best_model']}")
                        logger.info(f"   Average quality: {analysis['average_quality']:.1f}/10")
                        logger.info(f"   Total cost: ${analysis['total_cost']:.4f}")
                    
                    return result
                    
                elif response.status == 402:
                    # License error
                    error_detail = await response.json()
                    logger.error(f"❌ License error: {error_detail['detail']}")
                    return {"error": "license_required", "detail": error_detail['detail']}
                    
                else:
                    error_text = await response.text()
                    logger.error(f"❌ Summary generation failed: {response.status}")
                    logger.error(f"   Error: {error_text}")
                    return {"error": f"HTTP {response.status}", "detail": error_text}
                    
        except Exception as e:
            logger.error(f"❌ Summary generation exception: {e}")
            return {"error": "exception", "detail": str(e)}
    
    async def compare_models(
        self,
        data_context: str,
        focus_areas: List[str],
        summary_type: str = "comprehensive",
        target_audience: str = "board"
    ) -> Dict[str, Any]:
        """Force comparative analysis across all available models"""
        
        request_data = {
            "data_context": data_context,
            "focus_areas": focus_areas,
            "summary_type": summary_type,
            "target_audience": target_audience,
            "model": "all",
            "include_comparison": True,
            "include_recommendations": True,
            "max_length": 400
        }
        
        logger.info("🔄 Forcing model comparison...")
        
        try:
            async with self.session.post(
                f"{self.base_url}/compare-models",
                json=request_data,
                headers={"Content-Type": "application/json"}
            ) as response:
                
                if response.status == 200:
                    result = await response.json()
                    
                    comparison_meta = result['comparison_metadata']
                    logger.info(f"✅ Model comparison completed")
                    logger.info(f"   Request ID: {comparison_meta['request_id']}")
                    logger.info(f"   Models compared: {comparison_meta['models_compared']}")
                    logger.info(f"   Best model: {comparison_meta['best_model']}")
                    logger.info(f"   Total cost: ${comparison_meta['total_cost']:.4f}")
                    
                    return result
                else:
                    error_text = await response.text()
                    logger.error(f"❌ Model comparison failed: {response.status}")
                    return {"error": f"HTTP {response.status}", "detail": error_text}
                    
        except Exception as e:
            logger.error(f"❌ Model comparison exception: {e}")
            return {"error": "exception", "detail": str(e)}
    
    async def test_all_models(self) -> Dict[str, Any]:
        """Quick test of all models with sample data"""
        logger.info("🧪 Testing all models...")
        
        try:
            async with self.session.get(f"{self.base_url}/test-models") as response:
                if response.status == 200:
                    result = await response.json()
                    logger.info(f"✅ Model test completed: {result['test_status']}")
                    if result['test_status'] == 'success':
                        logger.info(f"   Models tested: {result['models_tested']}")
                        logger.info(f"   Best model: {result['best_model']}")
                    return result
                else:
                    error_text = await response.text()
                    logger.error(f"❌ Model test failed: {response.status}")
                    return {"test_status": "failed", "error": error_text}
        except Exception as e:
            logger.error(f"❌ Model test exception: {e}")
            return {"test_status": "error", "error": str(e)}


async def demonstrate_enhanced_api():
    """Demonstrate Enhanced NAJA API with Multi-LLM capabilities"""
    logger.info("🚀 NAJA Phase 6.1: Enhanced API Demonstration")
    logger.info("=" * 60)
    
    # Sample business data for testing
    sample_data = """
    Q3 2024 Business Performance Report:
    
    Financial Metrics:
    - Revenue: $18.5M (+22% YoY, +8% QoQ)
    - Gross Profit: $12.9M (69.7% margin, +2.1pp expansion)
    - EBITDA: $5.2M (28.1% margin, +3.2pp improvement)
    - Net Income: $3.1M (16.8% margin)
    - Cash Flow from Operations: $4.8M (+15% YoY)
    
    Customer Metrics:
    - New Customer Acquisitions: 380 (+15% QoQ)
    - Total Active Customers: 2,850 (+28% YoY)
    - Customer Churn Rate: 2.8% (-0.9pp improvement)
    - Net Revenue Retention: 118% (+3pp)
    - Customer Satisfaction Score: 8.7/10 (+0.4)
    
    Operational Highlights:
    - Employee Count: 150 (+25 new hires QoQ)
    - Product Release Velocity: 12 features shipped
    - System Uptime: 99.97% (industry-leading)
    - Geographic Expansion: 3 new markets (EMEA)
    """
    
    async with EnhancedNAJAClient() as client:
        
        # 1. Health Check
        logger.info("\n🏥 STEP 1: Health Check & Model Availability")
        health = await client.health_check()
        if health.get("status") != "healthy":
            logger.error("❌ API is not healthy. Stopping demonstration.")
            return
        
        # 2. Model Information
        logger.info("\n📋 STEP 2: Available Model Information")
        model_info = await client.get_model_info()
        if not model_info:
            logger.error("❌ Could not retrieve model information")
            return
        
        # 3. Test individual models
        logger.info("\n🦙 STEP 3: Testing Individual Models")
        
        models_to_test = ["llama", "mistral"]  # Start with free models
        for model in models_to_test:
            logger.info(f"\n   Testing {model.upper()}...")
            
            result = await client.generate_summary(
                data_context=sample_data,
                focus_areas=["financial_performance", "customer_metrics"],
                model=model,
                target_audience="executives"
            )
            
            if "error" not in result:
                response = result.get("response", {})
                if response:
                    metadata = response.get("metadata", {})
                    logger.info(f"   ✅ {model} completed:")
                    logger.info(f"      Quality: {metadata.get('quality_score', 'N/A')}/10")
                    logger.info(f"      Cost: ${metadata.get('cost', 0):.4f}")
                    logger.info(f"      Words: {metadata.get('word_count', 'N/A')}")
            else:
                logger.error(f"   ❌ {model} failed: {result.get('detail', 'Unknown error')}")
        
        # 4. Model Comparison
        logger.info("\n🔄 STEP 4: Comprehensive Model Comparison")
        
        comparison = await client.compare_models(
            data_context=sample_data,
            focus_areas=["financial_performance", "customer_metrics", "growth"],
            target_audience="board"
        )
        
        if "error" not in comparison:
            analysis = comparison.get("analysis", {})
            logger.info("✅ Model comparison results:")
            logger.info(f"   Best performing model: {analysis.get('best_model', 'N/A')}")
            logger.info(f"   Average quality score: {analysis.get('average_quality', 0):.1f}/10")
            
            # Show ranking
            ranking = analysis.get("quality_ranking", [])
            logger.info("   Quality ranking:")
            for rank_info in ranking[:3]:  # Top 3
                logger.info(f"      {rank_info['rank']}. {rank_info['model']}: {rank_info['quality_score']:.1f}/10 (${rank_info['cost']:.4f})")
            
            # Show best response preview
            best_response = comparison.get("best_response", {})
            if best_response:
                content = best_response.get("content", "")
                preview = content[:200] + "..." if len(content) > 200 else content
                logger.info(f"\n📄 Best response preview:")
                logger.info(f"   {preview}")
        
        # 5. Quick model test
        logger.info("\n🧪 STEP 5: Quick Model Test")
        test_result = await client.test_all_models()
        
        if test_result.get("test_status") == "success":
            logger.info("✅ All models test passed")
        else:
            logger.error(f"❌ Model test failed: {test_result.get('error', 'Unknown')}")
        
        logger.info("\n🎉 Enhanced API Demonstration Completed!")
        logger.info("=" * 60)
        logger.info("🚀 NAJA Phase 6.1: Multi-LLM Integration SUCCESS!")


if __name__ == "__main__":
    asyncio.run(demonstrate_enhanced_api())
