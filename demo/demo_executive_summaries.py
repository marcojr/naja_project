#!/usr/bin/env python3
"""
NAJA Executive Summary Generator - Live Demo
==========================================

Demo to generate real summaries with different models:
- 🦙 Llama 3.1 (Local, free)
- 🌟 Mistral 7B (Local, free)  
- 🔥 GPT-5 Mini (OpenAI API, paid)

Demonstrates differences in quality, style and insights between models.
"""

import asyncio
import logging
import sys
import os
from datetime import datetime

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from src.integrations.multi_llm_interface import MultiLLMInterface, LLMResponse

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class ExecutiveSummaryDemo:
    """Demo class for generating and comparing executive summaries"""
    
    def __init__(self):
        """Initialize demo with Multi-LLM interface"""
        self.multi_llm = MultiLLMInterface()
        self.test_scenarios = self._create_test_scenarios()
    
    def _create_test_scenarios(self) -> list:
        """Create realistic business scenarios for testing"""
        return [
            {
                "name": "Financial Q3 Scenario",
                "context": """
Q3 2024 Data:
- Revenue: $18.5M (+22% YoY)
- Customer Churn: 2.8% (-0.9% vs Q2)
- EBITDA: $5.2M (28% margin)
- New Customers: +380 (+15% QoQ)
- Cash Flow: $3.8M (+18% YoY)
- Employee Count: 245 (+12% YoY)
- Geographic Mix: North America 65%, Europe 25%, APAC 10%
                """,
                "focus": ["financial_performance", "customer_metrics", "growth"],
                "audience": "board"
            },
            {
                "name": "Operational Scenario",
                "context": """
Q3 Operational Metrics:
- Customer Satisfaction Score: 8.7/10 (+0.5)
- Product Uptime: 99.8% (target: 99.5%)
- Support Ticket Resolution: 4.2 hours avg (-25%)
- Sales Conversion Rate: 23% (+3.2%)
- Marketing CAC: $85 (-15% vs Q2)
- Product Development Velocity: 45 features delivered
- Team Productivity Score: 92% (+7%)
                """,
                "focus": ["operational_efficiency", "customer_metrics", "team_performance"],
                "audience": "executives"
            },
            {
                "name": "Strategic Scenario",
                "context": """
Strategic Update Q3:
- Market Share: 12% (+2% YoY)
- Competitive Positioning: #3 in category
- New Product Launch: 125% of target revenue
- Partnership Revenue: $2.1M (11% of total)
- R&D Investment: $1.8M (10% of revenue)
- International Expansion: 3 new markets
- Regulatory Compliance: 100% audit score
                """,
                "focus": ["strategic_growth", "market_position", "innovation"],
                "audience": "investors"
            }
        ]
    
    async def run_demo(self):
        """Run the complete executive summary demo"""
        logger.info("🎯 NAJA EXECUTIVE SUMMARY GENERATOR - LIVE DEMO")
        logger.info("=" * 70)
        
        try:
            # Initialize Multi-LLM system
            logger.info("🚀 Initializing Multi-LLM system...")
            if not await self.multi_llm.initialize():
                logger.error("❌ Failed to initialize Multi-LLM system")
                return
            
            available_models = list(self.multi_llm.available_models.keys())
            logger.info(f"✅ Available models: {', '.join(available_models)}")
            
            # Run scenarios
            for i, scenario in enumerate(self.test_scenarios, 1):
                logger.info(f"\n🎪 DEMO {i}: {scenario['name']}")
                logger.info("=" * 50)
                
                await self._run_scenario(scenario)
                
                if i < len(self.test_scenarios):
                    logger.info("\n" + "⏸️ " * 25)
                    input("Press ENTER for next scenario...")
                    logger.info("")
            
            logger.info("\n🎉 DEMO COMPLETE! All scenarios executed successfully!")
            
        except Exception as e:
            logger.error(f"❌ Demo failed: {e}")
        finally:
            self.multi_llm.close()
    
    async def _run_scenario(self, scenario: dict):
        """Run a single scenario with model comparison"""
        logger.info(f"📋 Context: {scenario['context'].strip()}")
        logger.info(f"🎯 Focus: {', '.join(scenario['focus'])}")
        logger.info(f"👥 Audience: {scenario['audience']}")
        
        # Create prompt
        prompt = self._create_executive_prompt(
            scenario['context'], 
            scenario['focus'], 
            scenario['audience']
        )
        
        logger.info("\n🔄 Generating summaries with ALL models...")
        
        try:
            # Generate with all models
            responses = await self.multi_llm.generate_response(prompt, "all")
            
            # Display results
            self._display_comparison(responses)
            
        except Exception as e:
            logger.error(f"❌ Scenario failed: {e}")
    
    def _create_executive_prompt(self, context: str, focus_areas: list, audience: str) -> str:
        """Create executive summary prompt"""
        return f"""
Create a professional executive summary based on the following data:

BUSINESS CONTEXT:
{context}

FOCUS AREAS:
- {', '.join(focus_areas)}

AUDIENCE:
- {audience}

INSTRUCTIONS:
- Executive and concise language
- Maximum 150 words
- Include strategic insights
- Highlight most important KPIs
- Termine com 2-3 recomendações práticas

EXECUTIVE SUMMARY:
"""
    
    def _display_comparison(self, responses: dict):
        """Display comparison of model responses"""
        logger.info("\n📊 MODEL COMPARISON:")
        logger.info("=" * 50)
        
        total_cost = 0
        model_rankings = []
        
        for model_key, response in responses.items():
            if response.error is None:
                logger.info(f"\n🤖 {response.model_name}:")
                logger.info(f"   🏷️  Model: {model_key}")
                logger.info(f"   📈 Quality: {response.quality_score:.1f}/10")
                logger.info(f"   ⏱️  Time: {response.generation_time:.1f}s")
                logger.info(f"   💰 Cost: ${response.cost:.4f}")
                logger.info(f"   📝 Words: {len(response.content.split())}")
                logger.info("   📄 Summary:")
                
                # Display formatted summary
                summary_lines = response.content.strip().split('\n')
                for line in summary_lines:
                    if line.strip():
                        logger.info(f"      {line.strip()}")
                
                total_cost += response.cost
                model_rankings.append((model_key, response.quality_score, response.cost))
                
                logger.info("   " + "-" * 60)
            else:
                logger.info(f"\n❌ {model_key}: {response.error}")
        
        # Summary stats
        logger.info(f"\n💰 TOTAL COST: ${total_cost:.4f}")
        
        # Rankings
        if model_rankings:
            model_rankings.sort(key=lambda x: x[1], reverse=True)  # Sort by quality
            logger.info("\n🏆 QUALITY RANKING:")
            for i, (model, quality, cost) in enumerate(model_rankings, 1):
                cost_info = "FREE" if cost == 0 else f"${cost:.4f}"
                logger.info(f"   {i}. {model}: {quality:.1f}/10 ({cost_info})")
    
    async def run_single_model_demo(self, model_name: str):
        """Run demo with a single specific model"""
        logger.info(f"🎯 DEMO: {model_name.upper()} ONLY")
        logger.info("=" * 40)
        
        try:
            if not await self.multi_llm.initialize():
                logger.error("❌ Failed to initialize Multi-LLM system")
                return
            
            scenario = self.test_scenarios[0]  # Use first scenario
            prompt = self._create_executive_prompt(
                scenario['context'], 
                scenario['focus'], 
                scenario['audience']
            )
            
            logger.info(f"🚀 Generating with {model_name}...")
            response = await self.multi_llm.generate_response(prompt, model_name)
            
            logger.info(f"\n📄 {response.model_name} Summary:")
            logger.info("=" * 40)
            logger.info(response.content)
            logger.info(f"\n🏷️  Model: {model_name}")
            logger.info(f"📊 Quality: {response.quality_score:.1f}/10")
            logger.info(f"⏱️  Time: {response.generation_time:.1f}s")
            logger.info(f"💰 Cost: ${response.cost:.4f}")
            logger.info(f"📝 Words: {len(response.content.split())}")
            
        except Exception as e:
            logger.error(f"❌ Single model demo failed: {e}")
        finally:
            self.multi_llm.close()


async def main():
    """Main demo function"""
    print("\n🎯 NAJA EXECUTIVE SUMMARY GENERATOR")
    print("🔥 Compare GPT-5 Mini vs Llama vs Mistral")
    print("=" * 50)
    
    demo = ExecutiveSummaryDemo()
    
    print("\nChoose demo mode:")
    print("1. 🔄 COMPLETE comparison (all models)")
    print("2. 🦙 Llama 3.1 only")
    print("3. 🌟 Mistral 7B only")
    print("4. 🔥 GPT-5 Mini only")
    
    try:
        choice = input("\nEnter your choice (1-4): ").strip()
        
        if choice == "1":
            await demo.run_demo()
        elif choice == "2":
            await demo.run_single_model_demo("llama")
        elif choice == "3":
            await demo.run_single_model_demo("mistral")
        elif choice == "4":
            await demo.run_single_model_demo("gpt5mini")
        else:
            print("❌ Invalid option!")
            
    except KeyboardInterrupt:
        print("\n👋 Demo cancelled by user")
    except Exception as e:
        print(f"❌ Error: {e}")


if __name__ == "__main__":
    asyncio.run(main())
