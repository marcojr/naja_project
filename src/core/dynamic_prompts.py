"""
NAJA Phase 4.1: Dynamic Prompt Design
====================================

Business-specific prompt templates for Phi-3.5-Mini summarization.
Supports 10+ enterprise data types with intelligent variable insertion.
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
from enum import Enum
import json

class BusinessDataType(Enum):
    """Supported business data types for summarization"""
    SALES_SUMMARY = "sales_summary"
    FINANCIAL_SUMMARY = "financial_summary"
    CUSTOMER_FEEDBACK = "customer_feedback"
    OPERATIONAL_METRICS = "operational_metrics"
    KPI_ALERTS = "kpi_alerts"
    MARKETING_PERFORMANCE = "marketing_performance"
    HR_ANALYTICS = "hr_analytics"
    INVENTORY_REPORT = "inventory_report"
    PROJECT_STATUS = "project_status"
    COMPLIANCE_METRICS = "compliance_metrics"

class SummaryStyle(Enum):
    """Different summary styles for different audiences"""
    EXECUTIVE = "executive"      # C-level, strategic focus
    TECHNICAL = "technical"      # Analysts, detailed metrics
    BRIEF = "brief"             # Quick updates, key points only

class DynamicPromptBuilder:
    """
    Core class for building context-aware business prompts for Phi-3.5-Mini.
    
    Features:
    - Business-specific templates
    - Dynamic variable insertion
    - Multi-audience styling
    - Quality optimization for AI models
    """
    
    def __init__(self):
        self.templates = self._load_prompt_templates()
        self.data_formatters = self._setup_data_formatters()
    
    def build_prompt(self, 
                    business_data: Dict[str, Any],
                    data_type: BusinessDataType,
                    style: SummaryStyle = SummaryStyle.EXECUTIVE,
                    max_words: int = 150) -> str:
        """
        Build a dynamic prompt optimized for Phi-3.5-Mini business summarization.
        
        Args:
            business_data: Raw business data (CSV/JSON processed)
            data_type: Type of business data (sales, financial, etc.)
            style: Target audience style (executive, technical, brief)
            max_words: Maximum words for the summary
            
        Returns:
            Formatted prompt ready for Phi-3.5-Mini inference
        """
        
        # 1. Get base template for data type and style
        template = self.templates[data_type.value][style.value]
        
        # 2. Format business data for prompt insertion
        formatted_data = self._format_business_data(business_data, data_type)
        
        # 3. Extract key variables
        variables = self._extract_variables(business_data, data_type)
        
        # 4. Build the complete prompt
        try:
            prompt = template.format(
                data_content=formatted_data,
                max_words=max_words,
                **variables
            )
        except KeyError as e:
            # Fallback for missing variables
            prompt = template.replace('{data_content}', formatted_data)
            prompt = prompt.replace('{max_words}', str(max_words))
            prompt = prompt.replace('{period}', variables.get('period', 'Current Period'))
        
        return prompt
    
    def _load_prompt_templates(self) -> Dict[str, Dict[str, str]]:
        """Load business-specific prompt templates"""
        return {
            # SALES SUMMARY TEMPLATES
            "sales_summary": {
                "executive": """Você é um analista sênior preparando um resumo executivo de vendas.

DADOS DE VENDAS - {period}:
{data_content}

Crie um resumo executivo focado em:
• Principais insights de performance
• Tendências de crescimento significativas  
• Recomendações estratégicas
• Fatores de risco e oportunidades

Resumo Executivo ({max_words} palavras máximo):""",

                "technical": """Análise técnica de performance de vendas para equipes operacionais.

MÉTRICAS DE VENDAS - {period}:
{data_content}

Forneça análise técnica incluindo:
• KPIs e métricas principais
• Performance vs targets
• Análise de conversão e funil
• Recomendações operacionais

Análise Técnica ({max_words} palavras máximo):""",

                "brief": """Resumo rápido de vendas para atualização gerencial.

Vendas {period}:
{data_content}

Pontos-chave ({max_words} palavras máximo):"""
            },
            
            # FINANCIAL SUMMARY TEMPLATES  
            "financial_summary": {
                "executive": """Análise financeira executiva para tomada de decisões estratégicas.

PERFORMANCE FINANCEIRA - {period}:
{data_content}

Prepare resumo financeiro executivo cobrindo:
• Indicadores financeiros principais
• Análise de rentabilidade e margem
• Posição de caixa e liquidez
• Recomendações estratégicas

Resumo Financeiro ({max_words} palavras máximo):""",

                "technical": """Relatório financeiro detalhado para equipe de controladoria.

DADOS FINANCEIROS - {period}:
{data_content}

Análise técnica incluindo:
• Demonstrativo de resultados
• Análise de custos e despesas
• Indicadores de eficiência
• Variações vs orçamento

Relatório Técnico ({max_words} palavras máximo):""",

                "brief": """Update financeiro rápido.

Financeiro {period}:
{data_content}

Resumo ({max_words} palavras máximo):"""
            },
            
            # CUSTOMER FEEDBACK TEMPLATES
            "customer_feedback": {
                "executive": """Insights estratégicos de feedback de clientes para liderança.

FEEDBACK DOS CLIENTES - {period}:
{data_content}

Análise executiva focada em:
• Satisfação geral e NPS
• Principais temas e tendências
• Impacto na retenção de clientes
• Ações estratégicas recomendadas

Insights de Clientes ({max_words} palavras máximo):""",

                "technical": """Análise detalhada de feedback para equipes de produto e CS.

ANÁLISE DE FEEDBACK - {period}:
{data_content}

Relatório técnico incluindo:
• Scores de satisfação detalhados
• Categorização de feedback
• Análise de sentimento
• Priorização de melhorias

Análise Técnica ({max_words} palavras máximo):""",

                "brief": """Resumo de feedback dos clientes.

Feedback {period}:
{data_content}

Principais pontos ({max_words} palavras máximo):"""
            },
            
            # OPERATIONAL METRICS TEMPLATES
            "operational_metrics": {
                "executive": """Resumo operacional estratégico para liderança executiva.

MÉTRICAS OPERACIONAIS - {period}:
{data_content}

Resumo estratégico cobrindo:
• Eficiência operacional geral
• Gargalos e oportunidades
• Impacto no resultado
• Iniciativas prioritárias

Resumo Operacional ({max_words} palavras máximo):""",

                "technical": """Relatório operacional detalhado para gestores de operações.

DADOS OPERACIONAIS - {period}:
{data_content}

Análise operacional incluindo:
• KPIs de produtividade
• Análise de capacidade
• Qualidade e eficiência
• Recomendações de processo

Relatório Operacional ({max_words} palavras máximo):""",

                "brief": """Update operacional.

Operações {period}:
{data_content}

Status ({max_words} palavras máximo):"""
            },
            
            # KPI ALERTS TEMPLATES
            "kpi_alerts": {
                "executive": """Alertas críticos de KPI para atenção executiva imediata.

ALERTAS DE KPI - {period}:
{data_content}

Análise de alertas críticos:
• KPIs fora dos limites aceitáveis
• Impacto potencial no negócio
• Causas prováveis identificadas
• Ações corretivas urgentes

Resumo de Alertas ({max_words} palavras máximo):""",

                "technical": """Análise técnica de alertas KPI para equipes responsáveis.

DETALHAMENTO DE ALERTAS - {period}:
{data_content}

Análise técnica incluindo:
• Métricas específicas afetadas
• Histórico e tendências
• Análise de causa raiz
• Planos de ação detalhados

Análise de Alertas ({max_words} palavras máximo):""",

                "brief": """Alertas KPI urgentes.

Alertas {period}:
{data_content}

Ação requerida ({max_words} palavras máximo):"""
            }
        }
    
    def _setup_data_formatters(self) -> Dict[str, callable]:
        """Setup specialized formatters for each business data type"""
        return {
            "sales_summary": self._format_sales_data,
            "financial_summary": self._format_financial_data,
            "customer_feedback": self._format_feedback_data,
            "operational_metrics": self._format_operational_data,
            "kpi_alerts": self._format_kpi_alerts_data
        }
    
    def _format_business_data(self, data: Dict[str, Any], data_type: BusinessDataType) -> str:
        """Format business data for optimal prompt insertion"""
        formatter = self.data_formatters.get(data_type.value, self._format_generic_data)
        return formatter(data)
    
    def _format_sales_data(self, data: Dict[str, Any]) -> str:
        """Format sales data with business intelligence"""
        formatted = []
        
        # Revenue and growth
        if 'total_revenue' in data:
            formatted.append(f"• Receita Total: R$ {data['total_revenue']:,.2f}")
        if 'growth_rate' in data:
            growth_sign = "+" if data['growth_rate'] >= 0 else ""
            formatted.append(f"• Taxa de Crescimento: {growth_sign}{data['growth_rate']:.1f}%")
        
        # Customer metrics
        if 'new_customers' in data:
            formatted.append(f"• Novos Clientes: {data['new_customers']:,}")
        if 'customer_retention' in data:
            formatted.append(f"• Retenção de Clientes: {data['customer_retention']:.1f}%")
        
        # Transaction details
        if 'transaction_count' in data:
            formatted.append(f"• Total de Transações: {data['transaction_count']:,}")
        if 'avg_deal_size' in data:
            formatted.append(f"• Ticket Médio: R$ {data['avg_deal_size']:,.2f}")
        
        # Product performance
        if 'top_products' in data:
            products = ', '.join(data['top_products'][:3])
            formatted.append(f"• Principais Produtos: {products}")
        
        return "\n".join(formatted)
    
    def _format_financial_data(self, data: Dict[str, Any]) -> str:
        """Format financial data with accounting focus"""
        formatted = []
        
        # P&L basics
        if 'revenue' in data:
            formatted.append(f"• Receita: R$ {data['revenue']:,.2f}")
        if 'expenses' in data:
            formatted.append(f"• Despesas: R$ {data['expenses']:,.2f}")
        if 'profit' in data:
            profit_text = "Lucro" if data['profit'] >= 0 else "Prejuízo"
            formatted.append(f"• {profit_text}: R$ {abs(data['profit']):,.2f}")
        
        # Margins and ratios
        if 'margin' in data:
            formatted.append(f"• Margem de Lucro: {data['margin']:.1f}%")
        if 'operating_ratio' in data:
            formatted.append(f"• Índice Operacional: {data['operating_ratio']:.1f}%")
        
        # Cash flow
        if 'cash_flow' in data:
            cf_sign = "+" if data['cash_flow'] >= 0 else ""
            formatted.append(f"• Fluxo de Caixa: R$ {cf_sign}{data['cash_flow']:,.2f}")
        
        return "\n".join(formatted)
    
    def _format_feedback_data(self, data: Dict[str, Any]) -> str:
        """Format customer feedback data with sentiment analysis"""
        formatted = []
        
        # Satisfaction scores
        if 'rating' in data:
            formatted.append(f"• Avaliação Média: {data['rating']:.1f}/5.0")
        if 'satisfaction_score' in data:
            formatted.append(f"• Score de Satisfação: {data['satisfaction_score']}%")
        if 'nps_score' in data:
            formatted.append(f"• NPS: {data['nps_score']}")
        
        # Volume and response
        if 'response_count' in data:
            formatted.append(f"• Total de Respostas: {data['response_count']:,}")
        
        # Key themes
        if 'themes' in data:
            themes = ', '.join(data['themes'][:4])
            formatted.append(f"• Principais Temas: {themes}")
        
        # Issues and concerns
        if 'issues' in data:
            issues = ', '.join(data['issues'][:3])
            formatted.append(f"• Questões Identificadas: {issues}")
        
        return "\n".join(formatted)
    
    def _format_operational_data(self, data: Dict[str, Any]) -> str:
        """Format operational metrics with efficiency focus"""
        formatted = []
        
        # Productivity metrics
        for key, value in data.items():
            if isinstance(value, (int, float)):
                if 'efficiency' in key.lower() or 'productivity' in key.lower():
                    formatted.append(f"• {key.replace('_', ' ').title()}: {value:.1f}%")
                elif 'time' in key.lower():
                    formatted.append(f"• {key.replace('_', ' ').title()}: {value:.1f} min")
                elif 'count' in key.lower() or 'volume' in key.lower():
                    formatted.append(f"• {key.replace('_', ' ').title()}: {value:,}")
                else:
                    formatted.append(f"• {key.replace('_', ' ').title()}: {value}")
        
        return "\n".join(formatted[:8])  # Limit to avoid context overflow
    
    def _format_kpi_alerts_data(self, data: Dict[str, Any]) -> str:
        """Format KPI alerts with urgency indicators"""
        formatted = []
        
        if 'alerts' in data:
            for alert in data['alerts'][:5]:  # Top 5 alerts
                severity = alert.get('severity', 'MEDIUM')
                kpi_name = alert.get('kpi_name', 'Unknown KPI')
                current_value = alert.get('current_value', 'N/A')
                threshold = alert.get('threshold', 'N/A')
                
                severity_icon = {"HIGH": "🔴", "MEDIUM": "🟡", "LOW": "🟢"}.get(severity, "⚪")
                formatted.append(f"{severity_icon} {kpi_name}: {current_value} (limite: {threshold})")
        
        return "\n".join(formatted)
    
    def _format_generic_data(self, data: Dict[str, Any]) -> str:
        """Generic formatter for unknown data types"""
        formatted = []
        for key, value in data.items():
            if isinstance(value, (int, float)):
                if 'amount' in key.lower() or 'revenue' in key.lower():
                    formatted.append(f"• {key.replace('_', ' ').title()}: R$ {value:,.2f}")
                elif 'rate' in key.lower() or 'percent' in key.lower():
                    formatted.append(f"• {key.replace('_', ' ').title()}: {value:.1f}%")
                else:
                    formatted.append(f"• {key.replace('_', ' ').title()}: {value:,}")
            elif isinstance(value, str) and len(value) < 100:
                formatted.append(f"• {key.replace('_', ' ').title()}: {value}")
        
        return "\n".join(formatted[:8])
    
    def _extract_variables(self, data: Dict[str, Any], data_type: BusinessDataType) -> Dict[str, Any]:
        """Extract key variables for prompt template insertion"""
        variables = {}
        
        # Standard variables
        variables['period'] = data.get('period', data.get('reporting_period', 'Período Atual'))
        variables['business_type'] = data_type.value.replace('_', ' ').title()
        
        # Data-specific variables
        if data_type == BusinessDataType.SALES_SUMMARY:
            variables['total_revenue'] = data.get('total_revenue', 0)
            variables['growth_rate'] = data.get('growth_rate', 0)
            variables['new_customers'] = data.get('new_customers', 0)
            
        elif data_type == BusinessDataType.FINANCIAL_SUMMARY:
            variables['revenue'] = data.get('revenue', 0)
            variables['profit'] = data.get('profit', 0)
            variables['margin'] = data.get('margin', 0)
            
        return variables

def test_dynamic_prompts():
    """Test the dynamic prompt builder with sample business data"""
    print("🧪 Testing NAJA Phase 4.1: Dynamic Prompt Design")
    print("=" * 55)
    
    builder = DynamicPromptBuilder()
    
    # Test scenarios
    test_scenarios = [
        {
            "name": "Sales Performance Q1",
            "data_type": BusinessDataType.SALES_SUMMARY,
            "data": {
                "period": "Q1 2025",
                "total_revenue": 1250000.75,
                "growth_rate": 18.5,
                "new_customers": 150,
                "customer_retention": 94.2,
                "transaction_count": 2847,
                "avg_deal_size": 439.12,
                "top_products": ["Enterprise Software", "Cloud Services", "Analytics Platform"]
            }
        },
        {
            "name": "Financial Summary January",
            "data_type": BusinessDataType.FINANCIAL_SUMMARY,
            "data": {
                "period": "Janeiro 2025",
                "revenue": 890000,
                "expenses": 654000,
                "profit": 236000,
                "margin": 26.5,
                "cash_flow": 189000,
                "operating_ratio": 73.5
            }
        },
        {
            "name": "Customer Feedback Analysis",
            "data_type": BusinessDataType.CUSTOMER_FEEDBACK,
            "data": {
                "period": "Q1 2025",
                "rating": 4.3,
                "satisfaction_score": 86,
                "nps_score": 67,
                "response_count": 1247,
                "themes": ["Quality", "Support Response", "Feature Requests", "Pricing"],
                "issues": ["Response Time", "Documentation", "Mobile App"]
            }
        }
    ]
    
    # Test different styles
    styles = [SummaryStyle.EXECUTIVE, SummaryStyle.TECHNICAL, SummaryStyle.BRIEF]
    
    for scenario in test_scenarios:
        print(f"\n📊 Scenario: {scenario['name']}")
        print("-" * 40)
        
        for style in styles:
            print(f"\n🎯 Style: {style.value.upper()}")
            
            prompt = builder.build_prompt(
                business_data=scenario["data"],
                data_type=scenario["data_type"],
                style=style,
                max_words=120
            )
            
            print(f"📝 Generated Prompt:")
            print(f"   {prompt[:200]}...")
            print(f"   Length: {len(prompt)} characters")
    
    print("\n✅ Dynamic Prompt Design Test Complete!")
    print("🚀 Ready for Phase 4.2: Phi-3.5-Mini Integration")

if __name__ == "__main__":
    test_dynamic_prompts()
