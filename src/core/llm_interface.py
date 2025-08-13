"""
NAJA Core: LLM Interface for Executive Summary Generation
========================================================

Interface for LLM operations supporting the RAG system.
Provides text generation capabilities for executive summaries.
"""

import logging
import asyncio
from typing import Dict, Any, Optional
from dataclasses import dataclass
import json

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


@dataclass
class LLMConfig:
    """Configuration for LLM interface"""
    model_name: str = "mock-llm"
    max_tokens: int = 1000
    temperature: float = 0.7
    timeout: int = 30


class LLMInterface:
    """
    LLM Interface for RAG-powered executive summary generation.
    
    Currently implements a mock LLM for demonstration purposes.
    Can be extended to integrate with actual LLM APIs (OpenAI, Azure OpenAI, etc.)
    """
    
    def __init__(self, config: Optional[LLMConfig] = None):
        """Initialize LLM interface"""
        self.config = config or LLMConfig()
        self.is_initialized = False
        logger.info(f"🤖 LLM Interface created with model: {self.config.model_name}")
    
    async def initialize(self) -> bool:
        """
        Initialize the LLM interface
        
        Returns:
            bool: True if initialization successful
        """
        try:
            logger.info("🚀 Initializing LLM interface...")
            
            # Simulate initialization delay
            await asyncio.sleep(0.5)
            
            self.is_initialized = True
            logger.info("✅ LLM interface initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"❌ LLM initialization failed: {e}")
            return False
    
    async def generate_response(self, prompt: str) -> str:
        """
        Generate response using LLM
        
        Args:
            prompt: Input prompt for generation
            
        Returns:
            Generated response text
        """
        if not self.is_initialized:
            raise RuntimeError("LLM interface not initialized")
        
        try:
            logger.info("🤖 Generating LLM response...")
            logger.info(f"📝 Prompt length: {len(prompt)} characters")
            
            # Simulate processing time
            await asyncio.sleep(1.0)
            
            # Generate mock executive summary
            response = self._generate_mock_executive_summary(prompt)
            
            logger.info(f"✅ Response generated ({len(response)} characters)")
            return response
            
        except Exception as e:
            logger.error(f"❌ LLM generation failed: {e}")
            return "Error generating response. Please try again."
    
    def _generate_mock_executive_summary(self, prompt: str) -> str:
        """
        Generate a mock executive summary based on the prompt
        This simulates what a real LLM would generate
        """
        
        # Extract key information from prompt
        has_financial_data = "revenue" in prompt.lower() or "profit" in prompt.lower()
        has_customer_data = "customer" in prompt.lower() or "churn" in prompt.lower()
        has_growth_data = "growth" in prompt.lower() or "yoy" in prompt.lower()
        
        # Build mock summary based on detected content
        summary_parts = []
        
        # Opening statement
        summary_parts.append("Q3 2024 delivered strong performance across key business metrics.")
        
        # Financial performance
        if has_financial_data:
            summary_parts.append("Revenue reached $12.5M, representing 18% year-over-year growth and maintaining our positive growth trajectory. Gross profit margins improved to 69.6%, demonstrating operational efficiency gains and pricing optimization.")
        
        # Customer metrics
        if has_customer_data:
            summary_parts.append("Customer acquisition accelerated with 450 new customers added (+25% QoQ), while churn improved significantly to 5.2% from 6.8% in Q2, indicating enhanced customer satisfaction and product-market fit.")
        
        # Growth and market position
        if has_growth_data:
            summary_parts.append("The business demonstrates robust growth fundamentals with EBITDA margins of 18.4% and strong cash flow generation of $3.1M (+22% YoY). Geographic diversification continues with North America (60%), Europe (25%), and expanding APAC presence (15%).")
        
        # Strategic recommendations (if context suggests business intelligence)
        if "best practices" in prompt.lower() or "guidelines" in prompt.lower():
            summary_parts.append("Strategic priorities for Q4 include: (1) Accelerating customer acquisition in high-growth segments, (2) Optimizing operational efficiency to maintain margin expansion, and (3) Strengthening market position through product innovation and geographic expansion.")
        
        # Conclusion
        summary_parts.append("The company is well-positioned for continued growth with strong fundamentals, improving unit economics, and clear strategic direction.")
        
        return " ".join(summary_parts)
    
    async def analyze_business_context(self, context: str, focus_areas: list) -> Dict[str, Any]:
        """
        Analyze business context and extract key insights
        
        Args:
            context: Business context text
            focus_areas: Areas to focus analysis on
            
        Returns:
            Analysis results with insights and recommendations
        """
        if not self.is_initialized:
            raise RuntimeError("LLM interface not initialized")
        
        logger.info(f"🔍 Analyzing business context for: {', '.join(focus_areas)}")
        
        # Simulate analysis processing
        await asyncio.sleep(0.5)
        
        # Mock analysis based on focus areas
        analysis = {
            "key_insights": [],
            "performance_indicators": {},
            "recommendations": [],
            "risk_factors": []
        }
        
        # Generate insights based on focus areas
        if "financial_performance" in focus_areas:
            analysis["key_insights"].append("Strong revenue growth with improving margins")
            analysis["performance_indicators"]["revenue_growth"] = "18% YoY"
            analysis["recommendations"].append("Continue focus on high-margin customer segments")
        
        if "customer_metrics" in focus_areas:
            analysis["key_insights"].append("Customer acquisition accelerating with improved retention")
            analysis["performance_indicators"]["churn_improvement"] = "5.2% (from 6.8%)"
            analysis["recommendations"].append("Invest in customer success initiatives")
        
        if "growth" in focus_areas:
            analysis["key_insights"].append("Sustainable growth model with strong cash generation")
            analysis["performance_indicators"]["cash_flow_growth"] = "22% YoY"
            analysis["recommendations"].append("Explore strategic expansion opportunities")
        
        logger.info(f"✅ Business analysis complete with {len(analysis['key_insights'])} insights")
        
        return analysis
    
    def close(self):
        """Close LLM interface and cleanup resources"""
        self.is_initialized = False
        logger.info("🔒 LLM interface closed")


async def test_llm_interface():
    """Test the LLM interface functionality"""
    logger.info("🧪 Testing LLM Interface")
    logger.info("=" * 40)
    
    llm = LLMInterface()
    
    try:
        # Test initialization
        if not await llm.initialize():
            logger.error("❌ LLM initialization failed")
            return False
        
        # Test response generation
        test_prompt = """
Create a comprehensive executive summary for executives based on:

BUSINESS DATA:
- Revenue: $12.5M (+18% YoY)
- Customer Acquisition: 450 new customers
- EBITDA: $2.3M (18.4% margin)

FOCUS AREAS: financial_performance, customer_metrics, growth
TARGET AUDIENCE: executives

RELEVANT BUSINESS CONTEXT:
Best practices include focusing on key metrics, providing actionable insights,
and maintaining executive-level clarity.

EXECUTIVE SUMMARY:
"""
        
        response = await llm.generate_response(test_prompt)
        
        logger.info("\n📄 Generated Response:")
        logger.info("-" * 30)
        logger.info(response)
        
        # Test business analysis
        logger.info("\n🔍 Testing Business Analysis...")
        analysis = await llm.analyze_business_context(
            "Q3 performance with strong revenue growth and customer metrics",
            ["financial_performance", "customer_metrics"]
        )
        
        logger.info("\n📊 Analysis Results:")
        logger.info(f"   Insights: {len(analysis['key_insights'])}")
        logger.info(f"   KPIs: {len(analysis['performance_indicators'])}")
        logger.info(f"   Recommendations: {len(analysis['recommendations'])}")
        
        logger.info("\n✅ LLM Interface: ALL TESTS PASSED!")
        return True
        
    except Exception as e:
        logger.error(f"❌ LLM test failed: {e}")
        return False
    
    finally:
        llm.close()


if __name__ == "__main__":
    asyncio.run(test_llm_interface())
