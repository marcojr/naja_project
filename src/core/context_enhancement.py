"""
NAJA Phase 4.3: Business Context Enhancement
==========================================

Enhances Phi-3.5-Mini summarization with RAG context and business vocabulary.
Integrates with existing MCP RAG Context service for historical intelligence.
"""

import asyncio
import json
import time
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass
import logging

from .phi35_integration import Phi35BusinessSummarizer, SummarizationResult
from .dynamic_prompts import BusinessDataType, SummaryStyle

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class BusinessContext:
    """Container for business context information"""
    historical_data: List[Dict[str, Any]]
    industry_benchmarks: Dict[str, float]
    company_vocabulary: List[str]
    previous_summaries: List[str]
    seasonal_patterns: Dict[str, Any]
    confidence_score: float

@dataclass
class EnhancedSummaryResult:
    """Enhanced summary result with context information"""
    summary: str
    context_enhanced: bool
    historical_insights: List[str]
    recommendations: List[str]
    confidence_score: float
    processing_time: float
    context_sources: List[str]
    metadata: Dict[str, Any]

class BusinessVocabularyManager:
    """Manages business-specific vocabulary and terminology"""
    
    def __init__(self):
        self.vocabularies = self._load_business_vocabularies()
        self.industry_terms = self._load_industry_terms()
        logger.info("✅ Business Vocabulary Manager initialized with GPU-mandatory context")
    
    def _load_business_vocabularies(self) -> Dict[str, List[str]]:
        """Load business vocabularies by data type"""
        return {
            "sales_summary": [
                "receita", "faturamento", "vendas", "revenue", "billing",
                "pipeline", "conversão", "funil", "prospects", "leads",
                "ticket médio", "LTV", "CAC", "ROI", "performance",
                "crescimento", "market share", "competitivo", "pricing"
            ],
            "financial_summary": [
                "lucro", "prejuízo", "margem", "EBITDA", "cashflow",
                "liquidez", "rentabilidade", "ROE", "ROA", "endividamento",
                "capital de giro", "DRE", "balanço", "orçamento",
                "projeção", "forecast", "budget", "variance"
            ],
            "customer_feedback": [
                "satisfação", "NPS", "CSAT", "CES", "churn", "retenção",
                "advocacy", "experiência", "jornada", "touchpoint",
                "feedback", "avaliação", "rating", "review", "survey",
                "loyalty", "engagement", "support", "atendimento"
            ],
            "operational_metrics": [
                "eficiência", "produtividade", "throughput", "capacity",
                "utilização", "downtime", "uptime", "SLA", "KPI",
                "benchmarking", "otimização", "processo", "workflow",
                "automação", "qualidade", "Six Sigma", "Lean"
            ]
        }
    
    def _load_industry_terms(self) -> Dict[str, List[str]]:
        """Load industry-specific terminology"""
        return {
            "technology": ["SaaS", "cloud", "API", "integration", "platform", "digital transformation"],
            "finance": ["fintech", "compliance", "regulatory", "audit", "risk management"],
            "retail": ["omnichannel", "inventory", "supply chain", "merchandising", "POS"],
            "healthcare": ["clinical", "patient care", "compliance", "regulatory", "quality assurance"],
            "manufacturing": ["production", "supply chain", "quality control", "lean manufacturing"]
        }
    
    def get_vocabulary_for_context(self, data_type: BusinessDataType, industry: str = None) -> List[str]:
        """Get relevant vocabulary for business context"""
        vocab = self.vocabularies.get(data_type.value, [])
        
        if industry and industry in self.industry_terms:
            vocab.extend(self.industry_terms[industry])
        
        return vocab

class MockRAGContextService:
    """Mock implementation of RAG Context service for Phase 4.3 testing"""
    
    def __init__(self):
        self.historical_summaries = self._load_mock_historical_data()
        self.benchmarks = self._load_mock_benchmarks()
    
    def _load_mock_historical_data(self) -> Dict[str, List[Dict]]:
        """Load mock historical business data"""
        return {
            "sales_summary": [
                {
                    "period": "Q4 2024",
                    "summary": "Q4 2024 apresentou crescimento de 12% com foco em novos mercados e expansão digital.",
                    "key_metrics": {"growth_rate": 12.0, "revenue": 1100000},
                    "insights": ["Expansão digital bem-sucedida", "Novos mercados promissores"]
                },
                {
                    "period": "Q3 2024", 
                    "summary": "Q3 mostrou estabilização após ajustes estratégicos com margem melhorada.",
                    "key_metrics": {"growth_rate": 8.5, "revenue": 980000},
                    "insights": ["Margem operacional otimizada", "Eficiência de custos"]
                }
            ],
            "financial_summary": [
                {
                    "period": "Dezembro 2024",
                    "summary": "Fechamento anual sólido com margens controladas e cashflow positivo.",
                    "key_metrics": {"margin": 24.8, "cashflow": 175000},
                    "insights": ["Gestão de caixa eficiente", "Controle de despesas efetivo"]
                }
            ],
            "customer_feedback": [
                {
                    "period": "Q4 2024",
                    "summary": "Satisfação mantida em alta com melhorias no atendimento ao cliente.",
                    "key_metrics": {"nps": 65, "satisfaction": 84},
                    "insights": ["Atendimento aprimorado", "Qualidade do produto reconhecida"]
                }
            ]
        }
    
    def _load_mock_benchmarks(self) -> Dict[str, Dict[str, float]]:
        """Load mock industry benchmarks"""
        return {
            "technology": {
                "growth_rate": 15.0,
                "profit_margin": 22.0,
                "customer_satisfaction": 82.0,
                "nps_score": 60.0
            },
            "general": {
                "growth_rate": 10.0,
                "profit_margin": 18.0,
                "customer_satisfaction": 78.0,
                "nps_score": 50.0
            }
        }
    
    async def retrieve_historical_context(self, 
                                        data_type: BusinessDataType, 
                                        lookback_months: int = 6) -> List[Dict[str, Any]]:
        """Retrieve historical context for business data type"""
        await asyncio.sleep(0.1)  # Simulate async operation
        
        historical = self.historical_summaries.get(data_type.value, [])
        return historical[:lookback_months]  # Return recent history
    
    async def get_industry_benchmarks(self, industry: str = "technology") -> Dict[str, float]:
        """Get industry benchmarks for comparison"""
        await asyncio.sleep(0.05)  # Simulate async operation
        
        return self.benchmarks.get(industry, self.benchmarks["general"])

class ContextEnhancedSummarizer:
    """Enhanced summarizer with RAG context and business intelligence"""
    
    def __init__(self):
        self.phi35_summarizer = Phi35BusinessSummarizer()
        self.rag_service = MockRAGContextService()
        self.vocab_manager = BusinessVocabularyManager()
        
        logger.info("✅ Context Enhanced Summarizer initialized")
    
    async def generate_enhanced_summary(self,
                                      business_data: Dict[str, Any],
                                      data_type: BusinessDataType,
                                      style: SummaryStyle = SummaryStyle.EXECUTIVE,
                                      industry: str = "technology",
                                      include_context: bool = True,
                                      max_words: int = 150) -> EnhancedSummaryResult:
        """Generate business summary with enhanced context"""
        start_time = time.time()
        
        logger.info(f"🎯 Generating enhanced {data_type.value} summary...")
        
        try:
            # 1. Get historical context from RAG
            historical_context = []
            industry_benchmarks = {}
            context_sources = []
            
            if include_context:
                logger.info("📚 Retrieving historical context...")
                historical_context = await self.rag_service.retrieve_historical_context(data_type)
                industry_benchmarks = await self.rag_service.get_industry_benchmarks(industry)
                context_sources = [f"Historical {data_type.value}", f"Industry benchmarks ({industry})"]
            
            # 2. Enhance business data with context
            enhanced_data = self._enhance_data_with_context(
                business_data, historical_context, industry_benchmarks
            )
            
            # 3. Generate base summary with Phi-3.5-Mini
            base_result = self.phi35_summarizer.summarize_business_data(
                business_data=enhanced_data,
                data_type=data_type,
                style=style,
                max_words=max_words,
                temperature=0.3
            )
            
            # 4. Enhance summary with insights and recommendations
            historical_insights = self._extract_historical_insights(
                enhanced_data, historical_context, data_type
            )
            
            recommendations = self._generate_recommendations(
                enhanced_data, historical_context, industry_benchmarks, data_type
            )
            
            # 5. Build enhanced result
            enhanced_result = EnhancedSummaryResult(
                summary=base_result.summary,
                context_enhanced=include_context,
                historical_insights=historical_insights,
                recommendations=recommendations,
                confidence_score=base_result.confidence_score,
                processing_time=time.time() - start_time,
                context_sources=context_sources,
                metadata={
                    "base_result": base_result.metadata,
                    "historical_periods": len(historical_context),
                    "benchmarks_used": len(industry_benchmarks),
                    "industry": industry,
                    "context_processing_time": time.time() - start_time - base_result.processing_time
                }
            )
            
            logger.info(f"✅ Enhanced summary generated in {enhanced_result.processing_time:.2f}s")
            
            return enhanced_result
            
        except Exception as e:
            logger.error(f"❌ Enhanced summarization failed: {e}")
            
            # Fallback to base summarization
            base_result = self.phi35_summarizer.summarize_business_data(
                business_data=business_data,
                data_type=data_type,
                style=style,
                max_words=max_words
            )
            
            return EnhancedSummaryResult(
                summary=base_result.summary,
                context_enhanced=False,
                historical_insights=[],
                recommendations=[],
                confidence_score=base_result.confidence_score * 0.8,  # Lower confidence due to no context
                processing_time=time.time() - start_time,
                context_sources=[],
                metadata={"error": str(e), "fallback_used": True}
            )
    
    def _enhance_data_with_context(self, 
                                 business_data: Dict[str, Any], 
                                 historical_context: List[Dict], 
                                 benchmarks: Dict[str, float]) -> Dict[str, Any]:
        """Enhance business data with historical and benchmark context"""
        enhanced_data = business_data.copy()
        
        # Add historical comparison
        if historical_context:
            latest_historical = historical_context[0]
            historical_metrics = latest_historical.get("key_metrics", {})
            
            # Add growth comparisons
            for key in ["revenue", "growth_rate", "margin", "nps_score"]:
                if key in business_data and key in historical_metrics:
                    current = business_data[key]
                    previous = historical_metrics[key]
                    
                    if previous > 0:
                        change = ((current - previous) / previous) * 100
                        enhanced_data[f"{key}_vs_previous"] = change
        
        # Add benchmark comparisons
        benchmark_mapping = {
            "growth_rate": "growth_rate",
            "margin": "profit_margin", 
            "satisfaction_score": "customer_satisfaction",
            "nps_score": "nps_score"
        }
        
        for data_key, benchmark_key in benchmark_mapping.items():
            if data_key in business_data and benchmark_key in benchmarks:
                current = business_data[data_key]
                benchmark = benchmarks[benchmark_key]
                
                enhanced_data[f"{data_key}_vs_benchmark"] = current - benchmark
        
        return enhanced_data
    
    def _extract_historical_insights(self, 
                                   enhanced_data: Dict[str, Any], 
                                   historical_context: List[Dict], 
                                   data_type: BusinessDataType) -> List[str]:
        """Extract insights from historical context"""
        insights = []
        
        if not historical_context:
            return insights
        
        # Trend analysis
        if len(historical_context) >= 2:
            insights.append("Tendência histórica analisada com base nos últimos períodos")
        
        # Growth pattern insights
        growth_vs_previous = enhanced_data.get("growth_rate_vs_previous")
        if growth_vs_previous is not None:
            if growth_vs_previous > 0:
                insights.append(f"Aceleração do crescimento (+{growth_vs_previous:.1f}pp vs período anterior)")
            else:
                insights.append(f"Desaceleração do crescimento ({growth_vs_previous:.1f}pp vs período anterior)")
        
        # Historical insights from past summaries
        for period_data in historical_context[:2]:  # Latest 2 periods
            period_insights = period_data.get("insights", [])
            for insight in period_insights[:1]:  # Top insight per period
                insights.append(f"Histórico: {insight}")
        
        return insights[:3]  # Limit to top 3 insights
    
    def _generate_recommendations(self, 
                                enhanced_data: Dict[str, Any], 
                                historical_context: List[Dict], 
                                benchmarks: Dict[str, float], 
                                data_type: BusinessDataType) -> List[str]:
        """Generate actionable recommendations based on context"""
        recommendations = []
        
        # Benchmark-based recommendations
        margin_vs_benchmark = enhanced_data.get("margin_vs_benchmark")
        if margin_vs_benchmark is not None:
            if margin_vs_benchmark < -2:
                recommendations.append("Revisar estrutura de custos para melhorar margem vs mercado")
            elif margin_vs_benchmark > 5:
                recommendations.append("Margem superior ao mercado - considerar estratégias de crescimento")
        
        growth_vs_benchmark = enhanced_data.get("growth_rate_vs_benchmark") 
        if growth_vs_benchmark is not None:
            if growth_vs_benchmark < -5:
                recommendations.append("Acelerar iniciativas de crescimento para alcançar benchmark de mercado")
        
        # Data type specific recommendations
        if data_type == BusinessDataType.SALES_SUMMARY:
            retention = enhanced_data.get("customer_retention", 0)
            if retention < 90:
                recommendations.append("Implementar programa de retenção de clientes")
            
            new_customers = enhanced_data.get("new_customers", 0)
            if new_customers > 100:
                recommendations.append("Otimizar processo de onboarding para novos clientes")
        
        elif data_type == BusinessDataType.FINANCIAL_SUMMARY:
            cash_flow = enhanced_data.get("cash_flow", 0)
            if cash_flow < 0:
                recommendations.append("Revisar gestão de fluxo de caixa e prazos de recebimento")
        
        elif data_type == BusinessDataType.CUSTOMER_FEEDBACK:
            nps = enhanced_data.get("nps_score", 0)
            if nps < 60:
                recommendations.append("Implementar ações para melhorar Net Promoter Score")
        
        return recommendations[:3]  # Limit to top 3 recommendations
    
    def cleanup(self):
        """Clean up resources"""
        self.phi35_summarizer.cleanup()

async def test_context_enhancement():
    """Test context-enhanced business summarization"""
    print("🧪 Testing NAJA Phase 4.3: Business Context Enhancement")
    print("=" * 60)
    
    # Initialize enhanced summarizer
    summarizer = ContextEnhancedSummarizer()
    
    # Test scenarios
    test_scenarios = [
        {
            "name": "Q1 Sales with Historical Context",
            "data_type": BusinessDataType.SALES_SUMMARY,
            "data": {
                "period": "Q1 2025",
                "total_revenue": 1250000.75,
                "growth_rate": 18.5,
                "new_customers": 150,
                "customer_retention": 94.2,
                "transaction_count": 2847,
                "avg_deal_size": 439.12
            }
        },
        {
            "name": "January Financial with Benchmarks",
            "data_type": BusinessDataType.FINANCIAL_SUMMARY,
            "data": {
                "period": "Janeiro 2025",
                "revenue": 890000,
                "expenses": 654000,
                "profit": 236000,
                "margin": 26.5,
                "cash_flow": 189000
            }
        }
    ]
    
    results = []
    
    for scenario in test_scenarios:
        print(f"\n📊 Scenario: {scenario['name']}")
        print("-" * 50)
        
        # Test with context enhancement
        print("\n🔍 WITH Context Enhancement:")
        enhanced_result = await summarizer.generate_enhanced_summary(
            business_data=scenario["data"],
            data_type=scenario["data_type"],
            style=SummaryStyle.EXECUTIVE,
            include_context=True,
            max_words=120
        )
        
        results.append(enhanced_result)
        
        print(f"✅ Enhanced Summary ({enhanced_result.processing_time:.2f}s):")
        print(f"   Confidence: {enhanced_result.confidence_score:.2f}")
        print(f"📝 Summary:")
        print(f"   {enhanced_result.summary[:200]}...")
        
        if enhanced_result.historical_insights:
            print(f"🔍 Historical Insights:")
            for insight in enhanced_result.historical_insights:
                print(f"   • {insight}")
        
        if enhanced_result.recommendations:
            print(f"💡 Recommendations:")
            for rec in enhanced_result.recommendations:
                print(f"   • {rec}")
        
        print(f"📚 Context Sources: {', '.join(enhanced_result.context_sources)}")
        
        # Compare with base summarization
        print(f"\n⚖️  WITHOUT Context (comparison):")
        base_result = await summarizer.generate_enhanced_summary(
            business_data=scenario["data"],
            data_type=scenario["data_type"],
            style=SummaryStyle.EXECUTIVE,
            include_context=False,
            max_words=120
        )
        
        print(f"📝 Base Summary:")
        print(f"   {base_result.summary[:150]}...")
        
        # Performance comparison
        context_benefit = enhanced_result.processing_time - base_result.processing_time
        print(f"⏱️  Context overhead: +{context_benefit:.2f}s")
    
    # Save results
    results_data = {
        "test_timestamp": datetime.now().isoformat(),
        "phase": "4.3 - Business Context Enhancement",
        "total_scenarios": len(results),
        "results": [
            {
                "summary": r.summary,
                "context_enhanced": r.context_enhanced,
                "historical_insights": r.historical_insights,
                "recommendations": r.recommendations,
                "confidence": r.confidence_score,
                "processing_time": r.processing_time,
                "context_sources": r.context_sources
            }
            for r in results
        ]
    }
    
    with open("context_enhancement_results.json", "w", encoding="utf-8") as f:
        json.dump(results_data, f, indent=2, ensure_ascii=False)
    
    print(f"\n💾 Results saved to: context_enhancement_results.json")
    print(f"✅ Phase 4.3 Context Enhancement Test Complete!")
    print(f"🚀 Ready for Phase 4.4: Production Pipeline")
    
    # Cleanup
    summarizer.cleanup()

if __name__ == "__main__":
    asyncio.run(test_context_enhancement())
