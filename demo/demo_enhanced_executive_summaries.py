#!/usr/bin/env python3
"""
NAJA Enhanced Executive Summary Generator - Professional Demo
==========================================================

World-class executive summary generation with:
- 🎯 Data-first prompt engineering
- 📊 Quality validation system
- 🔥 Board-ready outputs
- 💎 Professional ana    print("Choose professional demo mode:")
    print("1. 🔄 COMPLETE Professional Comparison (all models)")
    print("2. 🦙 Llama 3.1 Professional Analysis")
    print("3. 🌟 Mistral 7B Professional Analysis")
    print("4. 🔥 GPT-4o-mini Professional Analysis")
    print("5. 🚀 GPT-5 Mini Professional Analysis")
    print("5. 🚀 GPT-5 Mini Professional Analysis")

Models: Llama 3.1, Mistral 7B, GPT-4o-mini, GPT-5 Mini, GPT-5 Mini
"""

import asyncio
import logging
from typing import Dict, List
import sys
import os

# Add src to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from src.integrations.multi_llm_interface import MultiLLMInterface
from src.prompts.executive_summary_prompts import ExecutiveSummaryPromptEngine

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class WorldClassExecutiveSummaryDemo:
    """Professional Executive Summary Generator with Advanced Prompt Engineering"""
    
    def __init__(self):
        self.multi_llm = MultiLLMInterface()
        self.prompt_engine = ExecutiveSummaryPromptEngine()
        
        # Professional test scenarios with real business complexity
        self.test_scenarios = [
            {
                "name": "Financial Q3 Board Presentation",
                "context": """
Q3 2024 Financial Results:
- Revenue: $18.5M (+22% YoY, +6.8% QoQ)
- EBITDA: $5.2M (28% margin vs 24% Q2, 25% YoY)
- Customer Churn: 2.8% (-0.9pp vs Q2, -1.2pp YoY)
- New Customers: +380 (+15% QoQ, +32% YoY)
- Cash Flow: $3.8M (+18% YoY, -$0.2M vs Q2)
- Employee Count: 245 (+12% YoY, +8 vs Q2)
- Geographic Mix: North America 65%, Europe 25%, APAC 10%
- Customer CAC: $180 (-$15 vs Q2)
- Average Contract Value: $48k (+12% YoY)
                """,
                "focus": ["financial_performance", "customer_metrics", "growth"],
                "audience": "board",
                "scenario_type": "financial"
            },
            {
                "name": "Operational Excellence Review",
                "context": """
Q3 Operational Performance:
- Customer Satisfaction Score: 8.7/10 (+0.5 vs Q2, +1.1 YoY)
- Product Uptime: 99.8% (target: 99.5%, +0.3pp vs Q2)
- Support Ticket Resolution: 4.2 hours avg (-25% vs Q2, -35% YoY)
- Sales Conversion Rate: 23% (+3.2pp vs Q2, +5.1pp YoY)
- Marketing CAC: $85 (-15% vs Q2, -22% YoY)
- Product Development Velocity: 45 features delivered (+25% vs Q2)
- Team Productivity Score: 92% (+7pp vs Q2, +15pp YoY)
- First Response Time: 28 minutes (-12 minutes vs Q2)
                """,
                "focus": ["operational_efficiency", "customer_metrics", "team_performance"],
                "audience": "executives",
                "scenario_type": "operational"
            },
            {
                "name": "Strategic Growth & Innovation",
                "context": """
Q3 Strategic Initiatives:
- Market Share: 12% in core segment (+2pp vs Q2, +4pp YoY)
- New Product Revenue: $2.1M (11% of total, +180% YoY)
- R&D Investment: $1.8M (9.7% of revenue vs 8.2% Q2)
- Strategic Partnerships: 3 new enterprise deals ($4.2M pipeline)
- International Expansion: EU operations +45% QoQ, APAC +78% YoY
- Innovation Pipeline: 8 major features in development
- Competitive Win Rate: 67% (+12pp vs Q2, +19pp YoY)
- Brand Recognition Score: 74% (+8pp vs Q2)
                """,
                "focus": ["strategic_growth", "market_position", "innovation"],
                "audience": "investors",
                "scenario_type": "strategic"
            }
        ]
    
    async def run_professional_demo(self):
        """Run the complete professional executive summary demo"""
        logger.info("🎯 NAJA WORLD-CLASS EXECUTIVE SUMMARY GENERATOR")
        logger.info("💎 Professional Board-Ready Analysis")
        logger.info("=" * 80)
        
        try:
            # Initialize Multi-LLM system
            logger.info("🚀 Initializing Advanced Multi-LLM system...")
            if not await self.multi_llm.initialize():
                logger.error("❌ Failed to initialize Multi-LLM system")
                return
            
            available_models = list(self.multi_llm.available_models.keys())
            logger.info(f"✅ Available models: {', '.join(available_models)}")
            logger.info("🔥 Enhanced with professional prompt engineering")
            
            # Run scenarios
            for i, scenario in enumerate(self.test_scenarios, 1):
                logger.info(f"\n🎪 PROFESSIONAL DEMO {i}: {scenario['name']}")
                logger.info("=" * 60)
                
                await self._run_professional_scenario(scenario)
                
                if i < len(self.test_scenarios):
                    logger.info("\n" + "⏸️ " * 30)
                    input("Press ENTER for next professional scenario...")
                    logger.info("")
            
            logger.info("\n🎉 PROFESSIONAL DEMO COMPLETE! World-class analysis delivered!")
            
        except Exception as e:
            logger.error(f"❌ Demo failed: {e}")
        finally:
            self.multi_llm.close()
    
    async def _run_professional_scenario(self, scenario: dict):
        """Run a single scenario with professional prompt engineering"""
        logger.info(f"📋 Business Context: {scenario['name']}")
        logger.info(f"🎯 Focus Areas: {', '.join(scenario['focus'])}")
        logger.info(f"👥 Target Audience: {scenario['audience']}")
        logger.info(f"📊 Scenario Type: {scenario['scenario_type']}")
        
        # Create professional prompt based on scenario type
        if scenario['scenario_type'] == 'financial':
            prompt = self.prompt_engine.create_financial_focus_prompt(
                scenario['context'], 
                scenario['focus'], 
                scenario['audience']
            )
        elif scenario['scenario_type'] == 'operational':
            prompt = self.prompt_engine.create_operational_focus_prompt(
                scenario['context'], 
                scenario['focus'], 
                scenario['audience']
            )
        else:  # strategic
            prompt = self.prompt_engine.create_strategic_focus_prompt(
                scenario['context'], 
                scenario['focus'], 
                scenario['audience']
            )
        
        logger.info("\n🔄 Generating PROFESSIONAL summaries with ALL models...")
        logger.info("💎 Using advanced prompt engineering for board-quality output")
        
        try:
            # Generate with all models
            responses = await self.multi_llm.generate_response(prompt, "all")
            
            # Display professional comparison with quality analysis
            self._display_professional_comparison(responses, scenario['scenario_type'])
            
        except Exception as e:
            logger.error(f"❌ Professional scenario failed: {e}")
    
    def _display_professional_comparison(self, responses: dict, scenario_type: str):
        """Display professional comparison with quality validation"""
        logger.info("\n📊 PROFESSIONAL MODEL ANALYSIS:")
        logger.info("💎 Board-Ready Quality Assessment")
        logger.info("=" * 60)
        
        total_cost = 0
        model_analysis = []
        
        for model_key, response in responses.items():
            if response.error is None:
                # Professional quality validation
                quality_analysis = self.prompt_engine.validate_response_quality(response.content)
                
                logger.info(f"\n🤖 {response.model_name} - Professional Analysis:")
                logger.info(f"   🏷️  Model: {model_key}")
                logger.info(f"   📈 Base Quality: {response.quality_score:.1f}/10")
                logger.info(f"   💎 Professional Score: {quality_analysis['score']:.1f}/10")
                logger.info(f"   ⏱️  Generation Time: {response.generation_time:.1f}s")
                logger.info(f"   💰 Cost: ${response.cost:.4f}")
                logger.info(f"   📝 Words: {quality_analysis['word_count']} (target: ≤150)")
                logger.info(f"   📊 Data Points Used: {quality_analysis['number_count']}")
                logger.info(f"   📅 Temporal Comparisons: {quality_analysis['temporal_comparisons']}")
                
                # Quality issues
                if quality_analysis['issues']:
                    logger.info(f"   ⚠️  Quality Issues:")
                    for issue in quality_analysis['issues']:
                        logger.info(f"      • {issue}")
                else:
                    logger.info(f"   ✅ Professional Quality: PASSED")
                
                logger.info("   📄 Executive Summary:")
                
                # Display formatted summary with professional presentation
                summary_lines = response.content.strip().split('\n')
                for line in summary_lines:
                    if line.strip():
                        logger.info(f"      {line.strip()}")
                
                total_cost += response.cost
                model_analysis.append({
                    'model': model_key,
                    'name': response.model_name,
                    'base_quality': response.quality_score,
                    'professional_score': quality_analysis['score'],
                    'cost': response.cost,
                    'issues': len(quality_analysis['issues']),
                    'word_count': quality_analysis['word_count'],
                    'data_points': quality_analysis['number_count']
                })
                
                logger.info("   " + "-" * 70)
            else:
                logger.info(f"\n❌ {model_key}: {response.error}")
        
        # Professional summary analysis
        logger.info(f"\n💰 TOTAL INVESTMENT: ${total_cost:.4f}")
        
        # Professional rankings
        if model_analysis:
            # Sort by professional score
            model_analysis.sort(key=lambda x: x['professional_score'], reverse=True)
            
            logger.info("\n🏆 PROFESSIONAL QUALITY RANKING:")
            logger.info("💎 Board-Ready Assessment")
            for i, analysis in enumerate(model_analysis, 1):
                cost_info = "FREE" if analysis['cost'] == 0 else f"${analysis['cost']:.4f}"
                quality_status = "✅ BOARD-READY" if analysis['professional_score'] >= 8.0 else "⚠️ NEEDS IMPROVEMENT"
                
                logger.info(f"   {i}. {analysis['name']} ({analysis['model']}):")
                logger.info(f"      Professional Score: {analysis['professional_score']:.1f}/10 | {quality_status}")
                logger.info(f"      Data Integration: {analysis['data_points']} metrics | Cost: {cost_info}")
                logger.info(f"      Quality Issues: {analysis['issues']} | Words: {analysis['word_count']}")
        
        # Best practice recommendations
        logger.info(f"\n🎯 PROFESSIONAL RECOMMENDATIONS:")
        if model_analysis:
            best_model = model_analysis[0]
            if best_model['professional_score'] >= 9.0:
                logger.info(f"   🏆 EXCELLENCE: {best_model['name']} delivers board-ready quality")
            elif best_model['professional_score'] >= 8.0:
                logger.info(f"   ✅ PROFESSIONAL: {best_model['name']} meets executive standards")
            else:
                logger.info(f"   ⚠️ IMPROVEMENT NEEDED: All models require prompt engineering refinement")
        
        logger.info(f"   💡 For {scenario_type} scenarios: Focus on data-first presentation")

    async def run_single_professional_model(self, model_name: str):
        """Run professional demo with a single model"""
        logger.info(f"\n🎯 PROFESSIONAL SINGLE MODEL DEMO: {model_name.upper()}")
        logger.info("💎 Board-Ready Analysis")
        logger.info("=" * 50)
        
        try:
            if not await self.multi_llm.initialize():
                logger.error("❌ Failed to initialize Multi-LLM system")
                return
            
            scenario = self.test_scenarios[0]  # Use financial scenario
            prompt = self.prompt_engine.create_financial_focus_prompt(
                scenario['context'], 
                scenario['focus'], 
                scenario['audience']
            )
            
            logger.info(f"🚀 Generating professional summary with {model_name}...")
            response = await self.multi_llm.generate_response(prompt, model_name)
            
            # Professional quality analysis
            quality_analysis = self.prompt_engine.validate_response_quality(response.content)
            
            logger.info(f"\n📄 {response.model_name} Professional Executive Summary:")
            logger.info("=" * 50)
            logger.info(response.content)
            
            logger.info(f"\n💎 PROFESSIONAL QUALITY ANALYSIS:")
            logger.info(f"🏷️  Model: {model_name}")
            logger.info(f"📊 Base Quality: {response.quality_score:.1f}/10")
            logger.info(f"💎 Professional Score: {quality_analysis['score']:.1f}/10")
            logger.info(f"⏱️  Generation Time: {response.generation_time:.1f}s")
            logger.info(f"💰 Cost: ${response.cost:.4f}")
            logger.info(f"📝 Words: {quality_analysis['word_count']} (target: ≤150)")
            logger.info(f"📊 Data Points: {quality_analysis['number_count']}")
            logger.info(f"📅 Temporal Analysis: {quality_analysis['temporal_comparisons']}")
            
            if quality_analysis['issues']:
                logger.info(f"⚠️  Quality Issues:")
                for issue in quality_analysis['issues']:
                    logger.info(f"   • {issue}")
            else:
                logger.info(f"✅ Professional Quality: BOARD-READY")
            
        except Exception as e:
            logger.error(f"❌ Professional single model demo failed: {e}")
        finally:
            self.multi_llm.close()


async def main():
    """Main professional demo function"""
    print("\n🎯 NAJA WORLD-CLASS EXECUTIVE SUMMARY GENERATOR")
    print("💎 Professional Board-Ready Analysis")
    print("🔥 Advanced Prompt Engineering | Data-First Approach")
    print("=" * 70)
    
    demo = WorldClassExecutiveSummaryDemo()
    
    print("\nChoose professional demo mode:")
    print("1. 🔄 COMPLETE Professional Comparison (all models)")
    print("2. 🦙 Llama 3.1 Professional Analysis")
    print("3. 🌟 Mistral 7B Professional Analysis")
    print("4. 🔥 GPT-4o-mini Professional Analysis")
    print("5. 🚀 GPT-5 Mini Professional Analysis")
    
    try:
        choice = input("\nEnter your choice (1-5): ").strip()
        
        if choice == "1":
            await demo.run_professional_demo()
        elif choice == "2":
            await demo.run_single_professional_model("llama")
        elif choice == "3":
            await demo.run_single_professional_model("mistral")
        elif choice == "4":
            await demo.run_single_professional_model("gpt4omini")
        elif choice == "5":
            await demo.run_single_professional_model("gpt5mini")
        else:
            print("❌ Invalid option!")
            
    except KeyboardInterrupt:
        print("\n👋 Professional demo cancelled by user")
    except Exception as e:
        print(f"❌ Error: {e}")


if __name__ == "__main__":
    asyncio.run(main())
