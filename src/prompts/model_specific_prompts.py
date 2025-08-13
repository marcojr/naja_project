"""
NAJA Phase 6.2: Model-Specific Prompt Engineering
Advanced optimization system with tailored prompts for each LLM model
"""
import re
from typing import Dict, List, Any, Optional
from dataclasses import dataclass

@dataclass
class ModelPromptProfile:
    """Profile with optimal prompt strategies for each model"""
    name: str
    strengths: List[str]
    weaknesses: List[str]
    optimal_temperature: float
    prompt_style: str
    specific_instructions: List[str]
    fallback_model: Optional[str] = None

class ModelSpecificPromptEngine:
    """
    Advanced prompt engineering with model-specific optimization
    Each model gets tailored instructions based on observed performance patterns
    """
    
    def __init__(self):
        self.model_profiles = self._initialize_model_profiles()
        self.banned_phrases = [
            "operational excellence", "strategic initiatives", "market positioning",
            "comprehensive analysis", "robust growth", "strong performance", 
            "competitive advantage", "value proposition", "synergies",
            "best practices", "optimization", "leveraging", "scalable solutions",
            "end-to-end", "holistic approach", "seamless integration",
            "cutting-edge", "state-of-the-art", "world-class", "innovative solutions",
            "paradigm shift", "game-changer", "breakthrough", "revolutionary"
        ]
        
    def _initialize_model_profiles(self) -> Dict[str, ModelPromptProfile]:
        """Initialize optimized profiles for each model based on performance data"""
        return {
            "gpt4omini": ModelPromptProfile(
                name="GPT-4o-mini",
                strengths=["precise instruction following", "data integration", "conciseness"],
                weaknesses=["can be overly formal"],
                optimal_temperature=0.3,
                prompt_style="structured_executive",
                specific_instructions=[
                    "Use bullet points for clarity",
                    "Lead with hard numbers",
                    "Calculate percentages explicitly",
                    "End with 3 concrete actions"
                ]
            ),
            "gpt5mini": ModelPromptProfile(
                name="GPT-5 Mini",
                strengths=["creative data presentation", "executive tone", "efficiency"],
                weaknesses=["occasional buzzword usage", "fewer comparisons"],
                optimal_temperature=1.0,  # Fixed: only default supported
                prompt_style="executive_narrative",
                specific_instructions=[
                    "ABSOLUTELY FORBIDDEN: optimization, leverage, synergy, strategic",
                    "REQUIRED: Include 8+ YoY/QoQ comparisons",
                    "FORMAT: Use **bold headers** for sections",
                    "TONE: Direct CFO-to-board communication"
                ]
            ),
            "mistral": ModelPromptProfile(
                name="Mistral 7B",
                strengths=["direct communication", "efficiency"],
                weaknesses=["limited temporal analysis", "fewer data points"],
                optimal_temperature=0.7,
                prompt_style="data_focused",
                specific_instructions=[
                    "MANDATE: Every statement must include a number",
                    "CALCULATE: Show YoY and QoQ for ALL metrics mentioned",
                    "STRUCTURE: Lead each paragraph with a percentage",
                    "FOCUS: Revenue, margins, customer metrics ONLY"
                ],
                fallback_model="gpt4omini"
            ),
            "llama": ModelPromptProfile(
                name="Llama 3.1 8B",
                strengths=["comprehensive analysis"],
                weaknesses=["verbose", "buzzword prone", "generic output"],
                optimal_temperature=0.5,
                prompt_style="constrained_executive",
                specific_instructions=[
                    "WORD LIMIT: Exactly 120 words maximum",
                    "BANNED: Any word ending in -tion, -ity, -ness",
                    "REQUIRED: Start each sentence with a number",
                    "STYLE: Write like Warren Buffett - simple, direct, numbers-first"
                ],
                fallback_model="mistral"
            ),
            "claude": ModelPromptProfile(
                name="Claude 3.5 Sonnet",
                strengths=["analytical depth", "structured thinking"],
                weaknesses=["can be verbose", "formal tone"],
                optimal_temperature=0.4,
                prompt_style="analytical_executive",
                specific_instructions=[
                    "ANALYSIS: Lead with 3 key insights backed by data",
                    "STRUCTURE: Problem-Insight-Action format",
                    "METRICS: Include confidence intervals where relevant",
                    "TONE: Senior partner consulting style"
                ]
            )
        }
    
    def create_optimized_prompt(self, model_key: str, context: str, 
                              focus_areas: List[str], audience: str = "board") -> str:
        """Create model-specific optimized prompt"""
        
        if model_key not in self.model_profiles:
            return self._create_generic_prompt(context, focus_areas, audience)
        
        profile = self.model_profiles[model_key]
        
        # Extract financial metrics for data anchoring
        metrics = self._extract_metrics(context)
        
        # Build model-specific prompt
        if profile.prompt_style == "structured_executive":
            return self._create_structured_prompt(profile, context, metrics, focus_areas)
        elif profile.prompt_style == "executive_narrative":
            return self._create_narrative_prompt(profile, context, metrics, focus_areas)
        elif profile.prompt_style == "data_focused":
            return self._create_data_focused_prompt(profile, context, metrics, focus_areas)
        elif profile.prompt_style == "constrained_executive":
            return self._create_constrained_prompt(profile, context, metrics, focus_areas)
        else:
            return self._create_analytical_prompt(profile, context, metrics, focus_areas)
    
    def _create_structured_prompt(self, profile: ModelPromptProfile, context: str, 
                                 metrics: Dict, focus_areas: List[str]) -> str:
        """GPT-4o-mini optimized prompt"""
        return f"""You are a senior CFO presenting Q3 results to the board of directors.

PERFORMANCE DATA:
{context}

BOARD REQUIREMENTS:
• Maximum 150 words - every word must deliver value
• Lead with hard numbers and calculated changes
• Include YoY and QoQ comparisons for all key metrics
• End with exactly 3 concrete Q4 priorities
• NO corporate jargon - banned words: {', '.join(self.banned_phrases[:10])}

EXPECTED FORMAT:
**Q3 Performance:** [Revenue, margins, growth rates with YoY/QoQ]
**Key Drivers:** [What caused the changes - be specific]
**Watch Points:** [Risks with supporting data]
**Q4 Priorities:** [3 numbered actions with targets]

Focus areas: {', '.join(focus_areas)}

Write as a CFO who gets straight to the point with data."""

    def _create_narrative_prompt(self, profile: ModelPromptProfile, context: str, 
                                metrics: Dict, focus_areas: List[str]) -> str:
        """GPT-5 Mini optimized prompt - enhanced to avoid buzzwords"""
        return f"""You are preparing an executive briefing for board members who want data-driven insights.

BUSINESS CONTEXT:
{context}

CRITICAL CONSTRAINTS:
• MAXIMUM 150 words total
• FORBIDDEN WORDS: optimization, leverage, synergy, strategic, operational, comprehensive
• REQUIRED: Include 8+ YoY/QoQ percentage comparisons
• STYLE: Direct executive communication (think Tim Cook presenting earnings)

MANDATORY STRUCTURE:
**Key Metrics:** Revenue $X (+Y% YoY), EBITDA $X (+Y% QoQ), etc.
**Strategic Wins:** Specific achievements with numbers
**Risk Factors:** Concerns backed by data trends
**Q4 Priorities:** 3 numbered goals with measurable targets

Focus: {', '.join(focus_areas)}

Write like you're briefing the CEO before they present to investors. No fluff, just facts and implications."""

    def _create_data_focused_prompt(self, profile: ModelPromptProfile, context: str, 
                                   metrics: Dict, focus_areas: List[str]) -> str:
        """Mistral 7B optimized prompt - force data density"""
        return f"""EXECUTIVE SUMMARY BRIEF - Q3 BOARD PRESENTATION

SOURCE DATA:
{context}

MANDATORY RULES:
1. Every sentence must start with a number or percentage
2. Calculate and show YoY + QoQ for ALL metrics mentioned  
3. Maximum 140 words
4. No words ending in -tion, -ment, -ness, -ity
5. Focus ONLY on: Revenue, Margins, Customer Growth, Cash Flow

REQUIRED CALCULATIONS:
- Revenue growth: YoY % and QoQ %
- Margin changes: vs Q2 and vs Q3-2023
- Customer metrics: New adds, churn rate, growth %
- Cash position: Change from Q2

STRUCTURE:
Revenue: $X (+Y% YoY, +Z% QoQ)... 
Margins: X% (+Ypp vs Q2)...
Customers: +X (+Y% QoQ)...
Risks: [Data-backed concerns]
Actions: [3 numbered priorities]

Write like you're sending a brief to Warren Buffett - numbers first, context second."""

    def _create_constrained_prompt(self, profile: ModelPromptProfile, context: str, 
                                  metrics: Dict, focus_areas: List[str]) -> str:
        """Llama 3.1 8B optimized prompt - heavy constraints to fix verbosity"""
        return f"""Q3 BOARD SUMMARY - WARREN BUFFETT STYLE

DATA: {context}

RULES (VIOLATION = FAILURE):
• Exactly 120 words maximum
• Start each sentence with a number
• No words ending in: -tion, -ity, -ness, -ment, -ence
• No corporate speak - write like explaining to your grandmother
• Show YoY and QoQ for every metric

TEMPLATE:
"$18.5M revenue (+22% from 2023, +7% from Q2). 
$5.2M EBITDA (28% margin, up 4 points from Q2).
380 new customers (+15% from Q2, +45% from 2023).
2.8% churn (down 0.9 points from Q2).
65% revenue from North America (risk: too much).
Q4 goals: 1) X, 2) Y, 3) Z."

Focus: {', '.join(focus_areas)}

Write exactly like Warren Buffett's annual letter - simple words, big insights."""

    def _create_analytical_prompt(self, profile: ModelPromptProfile, context: str, 
                                 metrics: Dict, focus_areas: List[str]) -> str:
        """Claude 3.5 Sonnet optimized prompt"""
        return f"""EXECUTIVE ANALYSIS REQUEST - Q3 BOARD PRESENTATION

BUSINESS METRICS:
{context}

ANALYTICAL FRAMEWORK:
Apply McKinsey-style analysis with three key insights backed by quantitative evidence.

DELIVERABLE REQUIREMENTS:
• Maximum 150 words - consultant-quality conciseness
• Problem-Insight-Action structure
• Include confidence levels for key projections
• Senior partner presentation tone

FORMAT:
**Core Insight 1:** [Revenue/growth pattern with YoY/QoQ data]
**Core Insight 2:** [Profitability/efficiency trend analysis]  
**Core Insight 3:** [Risk/opportunity assessment]
**Recommended Actions:** [3 prioritized initiatives with success metrics]

Focus areas: {', '.join(focus_areas)}

Analyze like a senior strategy consultant presenting to Fortune 500 board."""

    def _create_generic_prompt(self, context: str, focus_areas: List[str], audience: str) -> str:
        """Fallback generic prompt"""
        return f"""Create a professional executive summary for {audience}.

CONTEXT: {context}
FOCUS: {', '.join(focus_areas)}

Requirements:
- Maximum 150 words
- Include specific numbers and comparisons
- Avoid corporate jargon
- Include actionable insights"""

    def _extract_metrics(self, context: str) -> Dict[str, Any]:
        """Extract financial metrics from context for prompt optimization"""
        metrics = {}
        
        # Extract revenue figures
        revenue_pattern = r'\$?(\d+(?:\.\d+)?)\s*[Mm]?\s*(?:revenue|sales)'
        revenue_matches = re.findall(revenue_pattern, context, re.IGNORECASE)
        if revenue_matches:
            metrics['revenue'] = revenue_matches[0]
        
        # Extract percentages
        percentage_pattern = r'(\d+(?:\.\d+)?)%'
        percentages = re.findall(percentage_pattern, context)
        metrics['percentages'] = percentages[:5]  # Limit to first 5
        
        # Extract growth indicators
        growth_pattern = r'(\+?\d+(?:\.\d+)?)%?\s*(?:YoY|QoQ|vs|growth)'
        growth_matches = re.findall(growth_pattern, context, re.IGNORECASE)
        metrics['growth_rates'] = growth_matches
        
        return metrics

    def get_fallback_model(self, model_key: str) -> Optional[str]:
        """Get fallback model for failed attempts"""
        if model_key in self.model_profiles:
            return self.model_profiles[model_key].fallback_model
        return "gpt4omini"  # Default fallback

    def validate_model_response(self, response: str, model_key: str) -> Dict[str, Any]:
        """Enhanced validation specific to model capabilities"""
        profile = self.model_profiles.get(model_key)
        if not profile:
            return self._basic_validation(response)
        
        validation = self._basic_validation(response)
        
        # Model-specific validations
        if model_key == "gpt5mini":
            # Extra strict on buzzwords for GPT-5 Mini
            forbidden_found = [word for word in self.banned_phrases 
                             if word.lower() in response.lower()]
            if forbidden_found:
                validation['score'] -= len(forbidden_found) * 2.0  # Harsh penalty
                validation['issues'].extend([f"Forbidden word: {word}" for word in forbidden_found])
        
        elif model_key == "mistral":
            # Require more temporal comparisons for Mistral
            temporal_count = len(re.findall(r'(?:YoY|QoQ|\+\d+%|\-\d+%)', response))
            if temporal_count < 4:
                validation['score'] -= 1.5
                validation['issues'].append(f"Needs more temporal comparisons (found {temporal_count}, need 4+)")
        
        elif model_key == "llama":
            # Strict word count for Llama
            if validation['word_count'] > 120:
                validation['score'] -= 2.0
                validation['issues'].append(f"Exceeds word limit: {validation['word_count']}/120")
        
        return validation

    def _basic_validation(self, response: str) -> Dict[str, Any]:
        """Basic response validation"""
        words = response.split()
        word_count = len(words)
        
        # Count numbers and percentages
        number_pattern = r'\d+(?:\.\d+)?'
        numbers = re.findall(number_pattern, response)
        
        # Count temporal comparisons
        temporal_pattern = r'(?:YoY|QoQ|vs\s+Q\d|vs\s+\d{4}|\+\d+%|\-\d+%)'
        temporal_comparisons = len(re.findall(temporal_pattern, response, re.IGNORECASE))
        
        # Check for banned phrases
        banned_found = [phrase for phrase in self.banned_phrases 
                       if phrase.lower() in response.lower()]
        
        # Calculate base score
        score = 8.0
        issues = []
        
        if word_count > 150:
            score -= 1.0
            issues.append(f"Too long: {word_count} words (max 150)")
        
        if len(numbers) < 5:
            score -= 1.0
            issues.append(f"Insufficient data points: {len(numbers)} (need 5+)")
        
        if temporal_comparisons < 3:
            score -= 1.0
            issues.append(f"Needs more temporal analysis: {temporal_comparisons} (need 3+)")
        
        if banned_found:
            score -= len(banned_found) * 0.5
            issues.extend([f"Contains banned phrase: {phrase}" for phrase in banned_found])
        
        return {
            'score': max(0, min(10, score)),
            'word_count': word_count,
            'number_count': len(numbers),
            'temporal_comparisons': temporal_comparisons,
            'banned_phrases': banned_found,
            'issues': issues
        }
