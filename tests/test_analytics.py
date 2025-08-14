#!/usr/bin/env python3
"""
Teste do sistema de analytics Phase 6.4
Cria dados de exemplo para testar dashboards e relatórios
"""

import asyncio
import random
from datetime import datetime, timedelta
from src.analytics.metrics_collector import MetricsCollector, LLMMetric, SystemMetric
from src.analytics.business_intelligence import BusinessIntelligenceEngine

async def create_sample_data():
    """Cria dados de exemplo para teste"""
    collector = MetricsCollector()
    
    print("🧪 Criando dados de exemplo para teste...")
    
    # Modelos LLM disponíveis
    models = ["gpt-4", "gpt-3.5-turbo", "claude-3", "gemini-pro"]
    
    # Criar métricas LLM dos últimos 7 dias
    end_time = datetime.now()
    start_time = end_time - timedelta(days=7)
    
    llm_metrics = []
    system_metrics = []
    
    for i in range(100):  # 100 operações de exemplo
        # Tempo aleatório nos últimos 7 dias
        random_time = start_time + timedelta(
            seconds=random.randint(0, int((end_time - start_time).total_seconds()))
        )
        
        model = random.choice(models)
        
        # Métricas LLM variadas por modelo
        if model == "gpt-4":
            latency = random.uniform(800, 2000)  # Mais lento mas melhor qualidade
            quality = random.uniform(8.5, 10.0)
            cost = random.uniform(0.01, 0.05)
        elif model == "gpt-3.5-turbo":
            latency = random.uniform(300, 800)   # Rápido e barato
            quality = random.uniform(7.0, 8.5)
            cost = random.uniform(0.001, 0.01)
        elif model == "claude-3":
            latency = random.uniform(600, 1200)  # Balanceado
            quality = random.uniform(8.0, 9.5)
            cost = random.uniform(0.005, 0.03)
        else:  # gemini-pro
            latency = random.uniform(400, 900)   # Rápido
            quality = random.uniform(7.5, 9.0)
            cost = random.uniform(0.002, 0.015)
        
        llm_metric = LLMMetric(
            timestamp=random_time,
            model=model,
            operation_type="summarize",
            latency_ms=latency,
            tokens_input=random.randint(500, 2000),
            tokens_output=random.randint(100, 500),
            cost_usd=cost,
            quality_score=quality,
            user_id=f"user_{random.randint(1, 10)}",
            success=random.random() > 0.05,  # 95% success rate
            error_message="" if random.random() > 0.05 else "Rate limit exceeded"
        )
        llm_metrics.append(llm_metric)
        
        # Métricas de sistema correspondentes
        system_metric = SystemMetric(
            timestamp=random_time,
            cpu_usage=random.uniform(20, 80),
            memory_usage=random.uniform(40, 90),
            disk_usage=random.uniform(30, 70),
            active_connections=random.randint(10, 100),
            cache_hit_rate=random.uniform(70, 95),
            error_rate=random.uniform(0, 5)
        )
        system_metrics.append(system_metric)
    
    # Salvar métricas no banco
    for metric in llm_metrics:
        await collector.record_llm_metric(metric)
    
    for metric in system_metrics:
        await collector.record_system_metric(metric)
    
    print(f"✅ Criadas {len(llm_metrics)} métricas LLM e {len(system_metrics)} métricas de sistema")
    
    # Testar business intelligence
    print("\n📊 Testando Business Intelligence...")
    bi_engine = BusinessIntelligenceEngine()
    
    # Gerar relatório executivo
    report = await bi_engine.generate_executive_report(days=7)
    
    print(f"📈 Relatório executivo gerado:")
    print(f"   - Total de operações: {report.total_summaries}")
    print(f"   - Custo total: ${report.total_cost_usd:.4f}")
    print(f"   - Qualidade média: {report.avg_quality_score:.1f}/10")
    print(f"   - Melhor modelo: {report.best_performing_model}")
    print(f"   - Insights gerados: {len(report.insights)}")
    
    print(f"\n💡 Principais insights:")
    for insight in report.insights[:3]:  # Top 3 insights
        print(f"   - [{insight.impact_level.upper()}] {insight.title}")
        print(f"     {insight.description}")
    
    print(f"\n🎯 Recomendações:")
    for rec in report.recommendations[:3]:  # Top 3 recomendações
        print(f"   - {rec}")
    
    print("\n✅ Teste concluído! Acesse:")
    print("   🌐 Dashboard: http://127.0.0.1:8080")
    print("   📊 Analytics Avançado: http://127.0.0.1:8080/analytics/advanced")
    print("   📋 Relatório Executivo: http://127.0.0.1:8080/reports/executive")

if __name__ == "__main__":
    asyncio.run(create_sample_data())
