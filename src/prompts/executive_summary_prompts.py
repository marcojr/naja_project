"""
Advanced Executive Summary Prompt Engineering System
Designed to generate board-ready, data-anchored executive summaries
"""
import re
from typing import Dict, List, Any

class ExecutiveSummaryPromptEngine:
    """
    Professional-grade prompt engineering for executive summaries
    Forces LLMs to anchor in data and avoid corporate buzzwords
    """
    
    def __init__(self):
        self.banned_phrases = [
            "operational excellence", "strategic initiatives", "market positioning",
            "comprehensive analysis", "robust growth", "strong performance", 
            "competitive advantage", "value proposition", "synergies",
            "best practices", "optimization", "leveraging", "scalable solutions",
            "end-to-end", "holistic approach", "seamless integration",
            "cutting-edge", "state-of-the-art", "world-class", "innovative solutions",
            "paradigm shift", "game-changer", "breakthrough", "revolutionary"
        ]
        
        self.required_elements = [
            "specific_numbers", "yoy_comparison", "qoq_comparison", 
            "actionable_priorities", "concrete_risks"
        ]
    
    def create_board_ready_prompt(self, context: str, focus_areas: List[str], audience: str) -> str:
        """Create a board-ready executive summary prompt"""
        
        # Extract numbers from context
        numbers = self._extract_financial_metrics(context)
        
        return f"""
You are a world-class executive consultant preparing a board presentation summary.

CRITICAL REQUIREMENTS:
1. ANCHOR EVERY INSIGHT in the specific numbers provided
2. CALCULATE and mention YoY/QoQ changes explicitly
3. AVOID corporate buzzwords - be direct and quantitative
4. MAXIMUM 150 words - every word must add value
5. Include concrete "watch-outs" with data backing

BANNED PHRASES (will result in rejection):
{', '.join(self.banned_phrases)}

REQUIRED STRUCTURE:
📊 KEY METRICS: [Use exact numbers with context]
🎯 WHAT'S WORKING: [Data-driven insights only]
⚠️ WATCH-OUTS: [Specific risks with numbers]
🚀 Q4 PRIORITIES: [Actionable items with targets]

BUSINESS CONTEXT:
{context}

FOCUS AREAS: {', '.join(focus_areas)}
AUDIENCE: {audience}

EXTRACTED METRICS TO REFERENCE:
{self._format_metrics_for_prompt(numbers)}

EXAMPLE QUALITY STANDARD:
"Revenue: $18.5M (+22% YoY). EBITDA: $5.2M (28% margin) — solid expansion with operational leverage. 
Churn: 2.8%, -0.9pp vs Q2 — retention improving. Watch-out: NA concentration 65% creates FX/regulatory risk."

Your response MUST:
- Reference at least 5 specific numbers from the data
- Calculate 3+ percentage changes (YoY/QoQ)
- Identify 2+ concrete risks with quantification
- Provide 3+ actionable Q4 priorities with targets
- Use executive language (CFO/CEO level)
- Zero fluff or consultantese

EXECUTIVE SUMMARY:
"""

    def _extract_financial_metrics(self, context: str) -> Dict[str, Any]:
        """Extract financial metrics from context using regex"""
        metrics = {}
        
        # Revenue patterns
        revenue_match = re.search(r'Revenue[:\s]*\$?([\d.,]+)([KMB]?)', context, re.IGNORECASE)
        if revenue_match:
            metrics['revenue'] = revenue_match.group(1) + revenue_match.group(2)
        
        # Growth patterns
        yoy_matches = re.findall(r'\+?(-?\d+(?:\.\d+)?)%\s*YoY', context, re.IGNORECASE)
        qoq_matches = re.findall(r'\+?(-?\d+(?:\.\d+)?)%\s*QoQ', context, re.IGNORECASE)
        
        if yoy_matches:
            metrics['yoy_growth'] = yoy_matches
        if qoq_matches:
            metrics['qoq_growth'] = qoq_matches
        
        # Margin patterns
        margin_match = re.search(r'(\d+(?:\.\d+)?)%\s*margin', context, re.IGNORECASE)
        if margin_match:
            metrics['margin'] = margin_match.group(1) + '%'
        
        # EBITDA patterns
        ebitda_match = re.search(r'EBITDA[:\s]*\$?([\d.,]+)([KMB]?)', context, re.IGNORECASE)
        if ebitda_match:
            metrics['ebitda'] = ebitda_match.group(1) + ebitda_match.group(2)
        
        # Churn patterns
        churn_match = re.search(r'Churn[:\s]*(\d+(?:\.\d+)?)%', context, re.IGNORECASE)
        if churn_match:
            metrics['churn'] = churn_match.group(1) + '%'
        
        # Geographic mix
        geo_matches = re.findall(r'(\w+)\s+(\d+)%', context)
        if geo_matches:
            metrics['geographic_mix'] = dict(geo_matches)
        
        return metrics
    
    def _format_metrics_for_prompt(self, metrics: Dict[str, Any]) -> str:
        """Format extracted metrics for inclusion in prompt"""
        if not metrics:
            return "No specific metrics detected - ensure you extract and use any numbers from the context"
        
        formatted = []
        for key, value in metrics.items():
            if key == 'geographic_mix':
                geo_str = ', '.join([f"{region} {pct}%" for region, pct in value.items()])
                formatted.append(f"Geographic Mix: {geo_str}")
            else:
                formatted.append(f"{key.replace('_', ' ').title()}: {value}")
        
        return '\n'.join(formatted)
    
    def validate_response_quality(self, response: str) -> Dict[str, Any]:
        """Validate if response meets quality standards"""
        issues = []
        score = 10.0
        
        # Check for banned phrases
        banned_found = []
        for phrase in self.banned_phrases:
            if phrase.lower() in response.lower():
                banned_found.append(phrase)
                score -= 1.0
        
        if banned_found:
            issues.append(f"Contains banned corporate buzzwords: {', '.join(banned_found)}")
        
        # Check for specific numbers
        number_count = len(re.findall(r'\$?[\d.,]+[KMB%]?', response))
        if number_count < 5:
            issues.append(f"Insufficient data anchoring: only {number_count} specific numbers found (need 5+)")
            score -= 2.0
        
        # Check for YoY/QoQ mentions
        yoy_qoq_count = len(re.findall(r'(YoY|QoQ|vs\s+Q\d+|year[- ]over[- ]year)', response, re.IGNORECASE))
        if yoy_qoq_count < 2:
            issues.append("Missing temporal comparisons (YoY/QoQ)")
            score -= 2.0
        
        # Check word count
        word_count = len(response.split())
        if word_count > 150:
            issues.append(f"Too verbose: {word_count} words (max 150)")
            score -= 1.0
        
        return {
            'score': max(0, score),
            'issues': issues,
            'word_count': word_count,
            'number_count': number_count,
            'temporal_comparisons': yoy_qoq_count
        }

    def create_financial_focus_prompt(self, context: str, focus_areas: List[str], audience: str) -> str:
        """ANTI-RESISTANCE Board-Ready Financial Prompt - Forces compliance"""
        
        # Extract specific metrics for validation
        metrics = self._extract_financial_metrics(context)
        
        return f"""
EXECUTIVE FINANCIAL REPORT - BOARD PRESENTATION
Role: Chief Financial Officer reporting to Board of Directors

DATA TO ANALYZE:
{context}

OUTPUT FORMAT (copy this structure exactly):
**Q3-2024 Board Summary**

**Performance:** Revenue $[exact amount from data] (+[exact %] YoY, +[exact %] QoQ). EBITDA $[exact amount] ([exact %] margin vs [exact %] Q2). Churn [exact %] ([up/down] [exact] pp vs Q2). New customers +[exact number] (+[exact %] QoQ). Geographic: NA [exact %]/ EU [exact %]/ APAC [exact %].

**What's Working:** 
• [specific achievement with numbers from data]
• [specific achievement with numbers from data]

**Watch-outs:**
• [specific risk with quantification from data] 
• [specific risk with quantification from data]

**Q4 Actions:** 
1. [specific action with measurable target]
2. [specific action with measurable target] 
3. [specific action with measurable target]

CRITICAL REQUIREMENTS:
- Use ONLY numbers from the provided data
- Include YoY and QoQ comparisons for every metric mentioned
- Maximum 150 words total
- Write in CFO voice: direct, quantitative, no marketing language
- Do NOT use: "comprehensive", "strategic", "operational excellence", "robust", "optimization"

Begin your response with "**Q3-2024 Board Summary**"
"""

    def create_operational_focus_prompt(self, context: str, focus_areas: List[str], audience: str) -> str:
        """Specialized prompt for operational scenarios"""
        return f"""
You are the COO presenting operational performance to executives. Focus on efficiency and execution.

CONTEXT: {context}
FOCUS: {', '.join(focus_areas)}
AUDIENCE: {audience}

REQUIREMENTS:
1. Start with operational KPIs (satisfaction, uptime, resolution time)
2. Show month-over-month improvements with percentages
3. Connect operational metrics to business impact
4. Identify operational bottlenecks with data

FORMAT (exactly 120-150 words):
Q3-2024 Operational Performance

[Key operational metrics with trends]
[Customer satisfaction and efficiency gains]
[Team productivity and delivery metrics]

Operational Wins: [2-3 efficiency improvements with numbers]
Bottlenecks: [2-3 operational risks with quantification]
Q4 Focus: [3 operational priorities with measurable targets]

WRITE LIKE A COO: Process-focused, efficiency-driven, scalability-minded.
"""

    def create_strategic_focus_prompt(self, context: str, focus_areas: List[str], audience: str) -> str:
        """Specialized prompt for strategic scenarios"""
        return f"""
You are the CEO presenting strategic progress to investors. Show vision execution with concrete results.

CONTEXT: {context}
FOCUS: {', '.join(focus_areas)}
AUDIENCE: {audience}

REQUIREMENTS:
1. Connect metrics to strategic objectives
2. Show market position and competitive advantages
3. Highlight innovation and growth investments
4. Address strategic risks and opportunities

FORMAT (exactly 120-150 words):
Q3-2024 Strategic Update

[Revenue growth and market expansion metrics]
[Innovation deliverables and competitive wins]
[Geographic expansion and strategic investments]

Strategic Progress: [2-3 strategic wins with business impact]
Market Risks: [2-3 strategic challenges with implications]
Investment Priorities: [3 strategic investments for Q4 with ROI targets]

WRITE LIKE A CEO: Vision-driven, market-focused, investor-minded.
"""
