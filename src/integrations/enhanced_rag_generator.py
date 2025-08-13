"""
NAJA Phase 6.1: LLM Router & RAG Integration
==========================================

Smart routing system that integrates Multi-LLM with existing RAG pipeline.
Replaces the mock LLM with intelligent model selection and comparison.
"""

import logging
import asyncio
from typing import Dict, Any, Optional, List, Union
from dataclasses import dataclass
import sys
import os

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from src.integrations.multi_llm_interface import MultiLLMInterface, LLMResponse, LLMModel, LicenseError
from src.rag.rag_executive_summary import ExecutiveSummaryRequest

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


@dataclass
class ComparativeAnalysis:
    """Analysis comparing multiple LLM responses"""
    responses: List[LLMResponse]
    best_model: str
    quality_ranking: List[Dict[str, Any]]
    cost_analysis: Dict[str, float]
    recommendation: str
    total_cost: float
    average_quality: float


class EnhancedRAGGenerator:
    """
    Enhanced RAG Executive Summary Generator with Multi-LLM support.
    
    Replaces mock LLM with intelligent routing across 4 models:
    - Llama 3.1 (Local, Free)
    - Mistral 7B (Local, Free)
    - GPT-4 Turbo (API, Paid)
    - Claude 3.5 (API, Paid)
    """
    
    def __init__(self):
        """Initialize Enhanced RAG with Multi-LLM"""
        self.multi_llm = MultiLLMInterface()
        self.is_initialized = False
        logger.info("🚀 Enhanced RAG Generator with Multi-LLM")
    
    async def initialize(self) -> bool:
        """Initialize the enhanced RAG system"""
        try:
            logger.info("🧠 Initializing Enhanced RAG with Multi-LLM...")
            
            # Initialize Multi-LLM interface
            if not await self.multi_llm.initialize():
                logger.error("❌ Failed to initialize Multi-LLM")
                return False
            
            # Show available models
            available = self.multi_llm.get_available_models()
            model_info = self.multi_llm.get_model_info()
            
            logger.info("📋 Available Models:")
            for model_key, is_available in available.items():
                info = model_info[model_key]
                status = "✅" if is_available else "❌"
                cost_info = f"({info['cost']})"
                logger.info(f"   {status} {info['name']} {cost_info}")
            
            self.is_initialized = True
            logger.info("✅ Enhanced RAG initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"❌ Enhanced RAG initialization failed: {e}")
            return False
    
    async def generate_executive_summary(
        self,
        request: ExecutiveSummaryRequest,
        model: str = "all",
        include_comparison: bool = True
    ) -> Union[Dict[str, Any], List[Dict[str, Any]]]:
        """
        Generate executive summary using specified model(s)
        
        Args:
            request: Executive summary request with context and parameters
            model: Model to use ("llama", "mistral", "gpt4", "claude", "all")
            include_comparison: Whether to include comparative analysis
            
        Returns:
            Single result or comparative analysis of all models
        """
        if not self.is_initialized:
            raise RuntimeError("Enhanced RAG not initialized")
        
        logger.info(f"🎯 Generating executive summary with model: {model}")
        logger.info(f"📊 Focus areas: {', '.join(request.focus_areas)}")
        logger.info(f"👥 Target audience: {request.target_audience}")
        
        # Create enhanced prompt with RAG context
        enhanced_prompt = self._create_enhanced_prompt(request)
        
        try:
            # Generate response(s)
            responses = await self.multi_llm.generate_response(enhanced_prompt, model)
            
            if isinstance(responses, list):
                # Multiple models - create comparative analysis
                return await self._create_comparative_analysis(responses, request)
            else:
                # Single model - format single response
                return self._format_single_response(responses, request)
                
        except LicenseError as e:
            logger.error(f"❌ License error: {e}")
            raise
        except Exception as e:
            logger.error(f"❌ Generation error: {e}")
            raise
    
    def _create_enhanced_prompt(self, request: ExecutiveSummaryRequest) -> str:
        """Create enhanced prompt with RAG context"""
        
        # Build context-aware prompt
        prompt_parts = [
            "Create a comprehensive executive summary for board presentation based on the following business context:",
            "",
            f"DATA CONTEXT:",
            request.data_context,
            "",
            f"FOCUS AREAS: {', '.join(request.focus_areas)}",
            f"TARGET AUDIENCE: {request.target_audience}",
            f"SUMMARY TYPE: {request.summary_type}",
            ""
        ]
        
        # Add specific requirements based on focus areas
        if "financial_performance" in request.focus_areas:
            prompt_parts.append("📊 FINANCIAL ANALYSIS REQUIREMENTS:")
            prompt_parts.append("- Analyze revenue trends and growth drivers")
            prompt_parts.append("- Evaluate profitability and margin expansion")
            prompt_parts.append("- Assess cash flow and financial health")
            prompt_parts.append("")
        
        if "customer_metrics" in request.focus_areas:
            prompt_parts.append("👥 CUSTOMER ANALYSIS REQUIREMENTS:")
            prompt_parts.append("- Examine customer acquisition and retention")
            prompt_parts.append("- Analyze churn patterns and satisfaction")
            prompt_parts.append("- Evaluate customer lifetime value trends")
            prompt_parts.append("")
        
        if "operational_efficiency" in request.focus_areas:
            prompt_parts.append("⚙️ OPERATIONAL ANALYSIS REQUIREMENTS:")
            prompt_parts.append("- Review process efficiency and automation")
            prompt_parts.append("- Assess resource utilization and productivity")
            prompt_parts.append("- Identify operational optimization opportunities")
            prompt_parts.append("")
        
        # Add audience-specific requirements
        if request.target_audience == "board":
            prompt_parts.append("🎯 BOARD PRESENTATION REQUIREMENTS:")
            prompt_parts.append("- Use executive-level language and strategic focus")
            prompt_parts.append("- Highlight key decisions and governance matters")
            prompt_parts.append("- Include risk assessment and mitigation strategies")
        elif request.target_audience == "investors":
            prompt_parts.append("💰 INVESTOR PRESENTATION REQUIREMENTS:")
            prompt_parts.append("- Emphasize growth potential and market opportunity")
            prompt_parts.append("- Focus on financial returns and value creation")
            prompt_parts.append("- Include competitive positioning and differentiation")
        
        prompt_parts.extend([
            "",
            "📋 EXECUTIVE SUMMARY STRUCTURE:",
            "1. Performance Highlights (2-3 key achievements)",
            "2. Strategic Analysis (context and implications)",
            "3. Action Items (3-4 prioritized recommendations)",
            "4. Outlook (forward-looking perspective)",
            "",
            "TONE: Professional, confident, data-driven",
            "LENGTH: Comprehensive yet concise (150-300 words)",
            "",
            "EXECUTIVE SUMMARY:"
        ])
        
        return "\n".join(prompt_parts)
    
    async def _create_comparative_analysis(
        self, 
        responses: List[LLMResponse], 
        request: ExecutiveSummaryRequest
    ) -> Dict[str, Any]:
        """Create comparative analysis of multiple LLM responses"""
        
        logger.info(f"📊 Creating comparative analysis of {len(responses)} responses")
        
        # Filter successful responses
        valid_responses = [r for r in responses if not r.error]
        
        if not valid_responses:
            raise RuntimeError("No valid responses generated")
        
        # Rank responses by quality
        quality_ranking = sorted(
            valid_responses, 
            key=lambda r: r.quality_score or 0, 
            reverse=True
        )
        
        # Calculate metrics
        total_cost = sum(r.cost for r in valid_responses)
        average_quality = sum(r.quality_score or 0 for r in valid_responses) / len(valid_responses)
        
        # Determine best model
        best_response = quality_ranking[0]
        best_model = best_response.model
        
        # Create cost analysis
        cost_analysis = {
            "total_cost": total_cost,
            "free_models": len([r for r in valid_responses if r.cost == 0]),
            "paid_models": len([r for r in valid_responses if r.cost > 0]),
            "most_expensive": max(valid_responses, key=lambda r: r.cost).model,
            "best_value": self._calculate_best_value(valid_responses)
        }
        
        # Generate recommendation
        recommendation = self._generate_model_recommendation(valid_responses, request)
        
        # Format quality ranking
        ranking_info = []
        for i, response in enumerate(quality_ranking, 1):
            ranking_info.append({
                "rank": i,
                "model": response.model,
                "quality_score": response.quality_score,
                "cost": response.cost,
                "response_time": response.response_time,
                "value_score": (response.quality_score or 0) / max(response.cost, 0.01)
            })
        
        return {
            "type": "comparative_analysis",
            "request_summary": {
                "focus_areas": request.focus_areas,
                "target_audience": request.target_audience,
                "summary_type": request.summary_type
            },
            "responses": [self._format_response_for_comparison(r) for r in valid_responses],
            "analysis": {
                "best_model": best_model,
                "quality_ranking": ranking_info,
                "cost_analysis": cost_analysis,
                "recommendation": recommendation,
                "total_cost": total_cost,
                "average_quality": average_quality,
                "models_tested": len(valid_responses)
            },
            "best_response": self._format_response_details(best_response),
            "timestamp": asyncio.get_event_loop().time()
        }
    
    def _format_single_response(self, response: LLMResponse, request: ExecutiveSummaryRequest) -> Dict[str, Any]:
        """Format single model response"""
        return {
            "type": "single_response",
            "request_summary": {
                "focus_areas": request.focus_areas,
                "target_audience": request.target_audience,
                "summary_type": request.summary_type
            },
            "response": self._format_response_details(response),
            "timestamp": asyncio.get_event_loop().time()
        }
    
    def _format_response_for_comparison(self, response: LLMResponse) -> Dict[str, Any]:
        """Format response for comparison view"""
        return {
            "model": response.model,
            "quality_score": response.quality_score,
            "cost": response.cost,
            "response_time": response.response_time,
            "word_count": len(response.content.split()),
            "preview": response.content[:150] + "..." if len(response.content) > 150 else response.content,
            "error": response.error
        }
    
    def _format_response_details(self, response: LLMResponse) -> Dict[str, Any]:
        """Format detailed response information"""
        return {
            "model": response.model,
            "content": response.content,
            "metadata": {
                "quality_score": response.quality_score,
                "cost": response.cost,
                "response_time": response.response_time,
                "tokens_used": response.tokens_used,
                "word_count": len(response.content.split()),
                "character_count": len(response.content)
            },
            "error": response.error
        }
    
    def _calculate_best_value(self, responses: List[LLMResponse]) -> str:
        """Calculate best value model (quality/cost ratio)"""
        best_value = max(
            responses,
            key=lambda r: (r.quality_score or 0) / max(r.cost, 0.01)
        )
        return best_value.model
    
    def _generate_model_recommendation(self, responses: List[LLMResponse], request: ExecutiveSummaryRequest) -> str:
        """Generate intelligent model recommendation"""
        
        # Sort by quality
        by_quality = sorted(responses, key=lambda r: r.quality_score or 0, reverse=True)
        best_quality = by_quality[0]
        
        # Find best free model
        free_models = [r for r in responses if r.cost == 0]
        best_free = max(free_models, key=lambda r: r.quality_score or 0) if free_models else None
        
        # Generate recommendation based on context
        if request.target_audience in ["board", "investors"]:
            return f"For {request.target_audience} presentations, recommend {best_quality.model} (highest quality: {best_quality.quality_score:.1f}/10) despite cost of ${best_quality.cost:.4f}"
        elif best_free and best_free.quality_score >= 8.0:
            return f"For regular use, {best_free.model} provides excellent quality ({best_free.quality_score:.1f}/10) at no cost"
        else:
            return f"Balanced recommendation: {best_quality.model} for critical reports, {best_free.model if best_free else 'Llama'} for routine analysis"
    
    def get_available_models(self) -> Dict[str, Any]:
        """Get information about available models"""
        if not self.is_initialized:
            return {"error": "Enhanced RAG not initialized"}
        
        return {
            "available_models": self.multi_llm.get_available_models(),
            "model_details": self.multi_llm.get_model_info()
        }
    
    def close(self):
        """Close Enhanced RAG and cleanup resources"""
        if self.multi_llm:
            self.multi_llm.close()
        self.is_initialized = False
        logger.info("🔒 Enhanced RAG Generator closed")


# CLI Interface for testing
async def test_enhanced_rag():
    """Test Enhanced RAG with Multi-LLM"""
    logger.info("🧪 Testing Enhanced RAG with Multi-LLM")
    logger.info("=" * 60)
    
    enhanced_rag = EnhancedRAGGenerator()
    
    try:
        # Initialize
        if not await enhanced_rag.initialize():
            logger.error("❌ Failed to initialize Enhanced RAG")
            return
        
        # Test data
        test_request = ExecutiveSummaryRequest(
            data_context="""
            Q3 2024 Performance Metrics:
            - Revenue: $18.5M (+22% YoY, +8% QoQ)
            - New Customers: 380 (+15% QoQ)
            - Customer Churn: 2.8% (-0.9pp improvement)
            - EBITDA: $5.2M (28% margin, +3pp expansion)
            - Employee Count: 150 (+25 QoQ)
            - Geographic Revenue: US 60%, EU 25%, APAC 15%
            - Product Usage: 85% weekly active users (+5pp)
            """,
            focus_areas=["financial_performance", "customer_metrics", "growth"],
            summary_type="comprehensive",
            target_audience="board"
        )
        
        # Test 1: All models comparison
        logger.info("\n🔄 Testing ALL models comparison...")
        comparison_result = await enhanced_rag.generate_executive_summary(test_request, "all")
        
        if comparison_result["type"] == "comparative_analysis":
            analysis = comparison_result["analysis"]
            logger.info(f"✅ Comparative analysis generated:")
            logger.info(f"   Models tested: {analysis['models_tested']}")
            logger.info(f"   Best model: {analysis['best_model']}")
            logger.info(f"   Average quality: {analysis['average_quality']:.1f}/10")
            logger.info(f"   Total cost: ${analysis['total_cost']:.4f}")
            logger.info(f"   Recommendation: {analysis['recommendation']}")
        
        # Test 2: Single model
        logger.info("\n🦙 Testing single model (Llama)...")
        single_result = await enhanced_rag.generate_executive_summary(test_request, "llama")
        
        if single_result["type"] == "single_response":
            response = single_result["response"]
            logger.info(f"✅ Single model response:")
            logger.info(f"   Model: {response['model']}")
            logger.info(f"   Quality: {response['metadata']['quality_score']:.1f}/10")
            logger.info(f"   Cost: ${response['metadata']['cost']:.4f}")
            logger.info(f"   Word count: {response['metadata']['word_count']}")
        
        # Test 3: License error handling
        logger.info("\n🔒 Testing license error handling...")
        try:
            await enhanced_rag.generate_executive_summary(test_request, "gpt4")
            logger.info("✅ GPT-4 available or handled gracefully")
        except LicenseError as e:
            logger.info(f"✅ License error properly handled: {e}")
        
        logger.info("\n✅ Enhanced RAG: ALL TESTS PASSED!")
        
    except Exception as e:
        logger.error(f"❌ Enhanced RAG test failed: {e}")
    
    finally:
        enhanced_rag.close()


if __name__ == "__main__":
    asyncio.run(test_enhanced_rag())
