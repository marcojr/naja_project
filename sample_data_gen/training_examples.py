#!/usr/bin/env python3
"""
🎯 Training Examples Generator
============================

Generate manual input → executive summary pairs for:
- Few-shot prompting
- Fine-tuning datasets  
- Automatic evaluation baselines

Author: LLM Knowledge Summarizer Team
Date: 2025-08-07
"""

import json
import pandas as pd
from pathlib import Path
from datetime import datetime, timedelta
import random

def generate_training_examples():
    """Generate 10 manual input → summary pairs based on real data patterns."""
    
    examples = []
    
    # Example 1: Sales Performance Summary
    examples.append({
        "id": "sales_monthly_001",
        "input_data": {
            "type": "sales_summary",
            "period": "July 2024",
            "metrics": {
                "total_revenue": "$2.4M",
                "deals_closed": 47,
                "avg_deal_size": "$51K",
                "win_rate": "32%",
                "top_region": "North America ($980K)",
                "top_product": "Premium System (18 deals)",
                "pipeline_health": "Strong - $5.2M in proposals"
            }
        },
        "executive_summary": "July delivered strong performance with $2.4M in revenue from 47 closed deals, maintaining our $51K average deal size. North America led regional performance at $980K, while Premium System dominated product sales with 18 deals. Our 32% win rate and healthy $5.2M proposal pipeline position us well for Q3 targets.",
        "summary_type": "sales_performance",
        "target_audience": "Sales Leadership",
        "key_insights": ["Strong regional performance", "Product concentration", "Healthy pipeline"]
    })
    
    # Example 2: Customer Health Dashboard
    examples.append({
        "id": "customer_health_001", 
        "input_data": {
            "type": "customer_metrics",
            "period": "Q2 2024",
            "metrics": {
                "total_customers": 2000,
                "churn_rate": "4.2%",
                "nps_score": 67,
                "support_tickets": 438,
                "avg_resolution_time": "2.1 days",
                "csat_score": "8.4/10",
                "expansion_revenue": "$340K"
            }
        },
        "executive_summary": "Q2 customer health metrics show resilient performance with 4.2% churn and strong satisfaction scores (NPS: 67, CSAT: 8.4/10). Support efficiency improved with 438 tickets resolved in 2.1 days average. Customer expansion generated $340K, indicating healthy account growth despite market headwinds.",
        "summary_type": "customer_health", 
        "target_audience": "Customer Success",
        "key_insights": ["Low churn rate", "High satisfaction", "Expansion growth"]
    })
    
    # Example 3: Financial Performance
    examples.append({
        "id": "financial_monthly_001",
        "input_data": {
            "type": "financial_summary", 
            "period": "August 2024",
            "metrics": {
                "revenue": "$3.1M",
                "gross_margin": "68%", 
                "operating_expenses": "$1.8M",
                "ebitda": "$329K",
                "cash_flow": "+$156K",
                "burn_rate": "$245K/month",
                "runway": "18 months"
            }
        },
        "executive_summary": "August financials demonstrate operational efficiency with $3.1M revenue and 68% gross margin. Operating leverage improved with $329K EBITDA despite $1.8M in expenses. Positive cash flow of $156K and controlled $245K monthly burn extend runway to 18 months, providing strategic flexibility.",
        "summary_type": "financial_performance",
        "target_audience": "Board/Investors", 
        "key_insights": ["Positive cash flow", "Margin improvement", "Extended runway"]
    })
    
    # Example 4: KPI Dashboard Alert
    examples.append({
        "id": "kpi_alert_001",
        "input_data": {
            "type": "kpi_alerts",
            "period": "Week of Sep 2-8, 2024", 
            "alerts": {
                "high_priority": [
                    "Customer Acquisition Cost increased 23% to $2,890",
                    "Website conversion rate dropped to 2.1% (-0.4pp)"
                ],
                "medium_priority": [
                    "Support first response time: 4.2hrs (+1.1hr)",
                    "Monthly recurring revenue growth: 12% (-2pp)"
                ],
                "positive_trends": [
                    "Product adoption rate: 89% (+5pp)",
                    "Customer lifetime value: $47K (+$3K)"
                ]
            }
        },
        "executive_summary": "Week of September 2nd shows mixed KPI performance requiring attention. Customer Acquisition Cost spiked 23% to $2,890 while website conversion dropped to 2.1%, suggesting marketing efficiency challenges. However, strong fundamentals remain with 89% product adoption and $47K lifetime value growth, indicating solid product-market fit despite acquisition headwinds.",
        "summary_type": "kpi_alerts",
        "target_audience": "Operations Team",
        "key_insights": ["Marketing efficiency decline", "Strong product metrics", "Customer value growth"]
    })
    
    # Example 5: Executive Quarterly Review
    examples.append({
        "id": "quarterly_review_001",
        "input_data": {
            "type": "quarterly_review",
            "period": "Q3 2024",
            "categories": {
                "revenue": {"actual": "$8.7M", "target": "$8.2M", "variance": "+6%"},
                "customers": {"new": 245, "churned": 31, "net_growth": "214"},
                "product": {"features_shipped": 23, "uptime": "99.7%", "bugs_resolved": 156},
                "team": {"headcount": 127, "hires": 18, "retention": "94%"},
                "market": {"competition": "increasing", "opportunities": "AI adoption", "threats": "economic uncertainty"}
            }
        },
        "executive_summary": "Q3 exceeded revenue targets by 6% reaching $8.7M, driven by strong net customer growth of 214 accounts. Product reliability maintained at 99.7% uptime while shipping 23 features and resolving 156 bugs. Team expansion of 18 hires brought headcount to 127 with 94% retention. Market dynamics show increasing competition but significant AI adoption opportunities despite economic headwinds.",
        "summary_type": "quarterly_review",
        "target_audience": "Executive Team",
        "key_insights": ["Revenue target beat", "Strong customer growth", "Product stability", "Team scaling success"]
    })
    
    # Example 6: Support Operations Summary
    examples.append({
        "id": "support_ops_001",
        "input_data": {
            "type": "support_metrics",
            "period": "September 2024",
            "metrics": {
                "total_tickets": 512,
                "by_priority": {"critical": 23, "high": 89, "medium": 234, "low": 166},
                "resolution_times": {"critical": "45min", "high": "4.2hrs", "medium": "1.8days", "low": "3.1days"},
                "satisfaction": {"score": 8.6, "response_rate": "67%"},
                "top_issues": ["Integration setup (89)", "Performance questions (67)", "Billing inquiries (45)"]
            }
        },
        "executive_summary": "September support operations handled 512 tickets with strong performance across priorities. Critical issues averaged 45-minute resolution while maintaining 8.6/10 satisfaction scores. Integration setup dominated inquiries (89 tickets), suggesting opportunity for improved onboarding documentation. High satisfaction with 67% response rate indicates effective customer communication.",
        "summary_type": "support_operations", 
        "target_audience": "Support Leadership",
        "key_insights": ["Fast critical resolution", "High satisfaction", "Integration pain points"]
    })
    
    # Example 7: Product Usage Analytics
    examples.append({
        "id": "product_usage_001",
        "input_data": {
            "type": "product_analytics",
            "period": "August 2024",
            "metrics": {
                "daily_active_users": 1847,
                "feature_adoption": {"reporting": "89%", "automation": "67%", "integrations": "45%"},
                "user_engagement": {"avg_session": "23min", "pages_per_session": 8.4, "bounce_rate": "12%"},
                "cohort_retention": {"week_1": "78%", "week_4": "56%", "week_12": "41%"}
            }
        },
        "executive_summary": "August product metrics show healthy engagement with 1,847 daily active users spending 23 minutes per session. Reporting leads feature adoption at 89%, while automation (67%) and integrations (45%) present growth opportunities. Strong retention curves with 78% week-1 and 41% week-12 retention indicate solid product stickiness.",
        "summary_type": "product_analytics",
        "target_audience": "Product Team", 
        "key_insights": ["High engagement", "Feature adoption gaps", "Strong retention"]
    })
    
    # Example 8: Marketing Performance
    examples.append({
        "id": "marketing_perf_001",
        "input_data": {
            "type": "marketing_metrics", 
            "period": "July 2024",
            "channels": {
                "paid_search": {"spend": "$45K", "leads": 234, "cpl": "$192", "conversion": "12%"},
                "content": {"views": "89K", "leads": 167, "cpl": "$89", "conversion": "8%"}, 
                "social": {"spend": "$12K", "leads": 78, "cpl": "$154", "conversion": "15%"},
                "email": {"sends": "245K", "opens": "23%", "clicks": "4.2%", "conversions": 89}
            }
        },
        "executive_summary": "July marketing delivered 568 total leads across channels with social media showing highest conversion at 15%. Content marketing achieved lowest cost-per-lead at $89 while paid search provided volume at $192 CPL. Email performance remained steady with 23% open rates, generating 89 conversions from 245K sends.",
        "summary_type": "marketing_performance",
        "target_audience": "Marketing Leadership", 
        "key_insights": ["Social highest conversion", "Content most efficient", "Steady email performance"]
    })
    
    # Example 9: Competitive Intelligence
    examples.append({
        "id": "competitive_intel_001",
        "input_data": {
            "type": "competitive_analysis",
            "period": "Q3 2024", 
            "competitors": {
                "competitor_a": {"market_share": "23%", "pricing": "+15% vs us", "features": "similar", "weakness": "poor support"},
                "competitor_b": {"market_share": "31%", "pricing": "-8% vs us", "features": "more advanced", "weakness": "complex setup"},
                "competitor_c": {"market_share": "12%", "pricing": "+25% vs us", "features": "basic", "weakness": "limited integrations"}
            },
            "our_position": {"market_share": "18%", "differentiators": ["ease of use", "support quality", "integration breadth"]}
        },
        "executive_summary": "Q3 competitive landscape shows Competitor B leading at 31% market share with advanced features but complex setup. Our 18% position leverages superior support quality and integration breadth against their weaknesses. Competitor A's poor support and Competitor C's limited integrations create opportunities for our differentiated approach.",
        "summary_type": "competitive_intelligence",
        "target_audience": "Strategy Team",
        "key_insights": ["Support advantage", "Integration strength", "Simplicity differentiator"]
    })
    
    # Example 10: Risk Assessment Summary  
    examples.append({
        "id": "risk_assessment_001",
        "input_data": {
            "type": "risk_dashboard",
            "period": "September 2024",
            "risks": {
                "high": [
                    {"risk": "Key customer contract renewal", "probability": "30%", "impact": "$890K", "mitigation": "Executive engagement started"},
                    {"risk": "Competitive pricing pressure", "probability": "70%", "impact": "$1.2M", "mitigation": "Value-based pricing strategy"}
                ],
                "medium": [
                    {"risk": "Technical talent shortage", "probability": "60%", "impact": "$450K", "mitigation": "Enhanced recruiting process"},
                    {"risk": "Economic downturn impact", "probability": "40%", "impact": "$750K", "mitigation": "Budget scenario planning"}
                ]
            }
        },
        "executive_summary": "September risk assessment identifies competitive pricing pressure as primary concern with 70% probability and $1.2M impact, being addressed through value-based pricing strategy. Key customer renewal risk requires continued executive engagement given $890K exposure. Technical talent and economic risks remain monitored with active mitigation plans in place.",
        "summary_type": "risk_assessment", 
        "target_audience": "Executive Team",
        "key_insights": ["Pricing pressure primary risk", "Customer retention focus", "Talent acquisition challenges"]
    })
    
    return examples

def save_training_examples(examples, output_dir="generated_data"):
    """Save training examples in multiple formats."""
    output_path = Path(__file__).parent / output_dir
    output_path.mkdir(exist_ok=True)
    
    # Save as JSON for easy loading
    json_path = output_path / "training_examples.json"
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(examples, f, indent=2, ensure_ascii=False)
    
    # Save as JSONL for training frameworks
    jsonl_path = output_path / "training_examples.jsonl" 
    with open(jsonl_path, 'w', encoding='utf-8') as f:
        for example in examples:
            f.write(json.dumps(example, ensure_ascii=False) + '\n')
    
    # Save as CSV for analysis
    csv_data = []
    for example in examples:
        csv_data.append({
            'id': example['id'],
            'input_type': example['input_data']['type'],
            'period': example['input_data']['period'],
            'input_json': json.dumps(example['input_data'], ensure_ascii=False),
            'executive_summary': example['executive_summary'],
            'summary_type': example['summary_type'],
            'target_audience': example['target_audience'],
            'key_insights': ', '.join(example['key_insights'])
        })
    
    df = pd.DataFrame(csv_data)
    csv_path = output_path / "training_examples.csv"
    df.to_csv(csv_path, index=False)
    
    print(f"✅ Training examples saved:")
    print(f"   📄 JSON: {json_path}")
    print(f"   📄 JSONL: {jsonl_path}")  
    print(f"   📊 CSV: {csv_path}")
    print(f"   📈 Total examples: {len(examples)}")
    
    return json_path, jsonl_path, csv_path

def create_few_shot_prompt_template():
    """Create a few-shot prompt template using the training examples."""
    
    template = """# Executive Summary Generator

You are an expert business analyst who creates concise, executive-level summaries from raw data.

## Examples:

### Example 1:
**Input Data:**
```json
{
  "type": "sales_summary",
  "period": "July 2024", 
  "metrics": {
    "total_revenue": "$2.4M",
    "deals_closed": 47,
    "avg_deal_size": "$51K", 
    "win_rate": "32%",
    "top_region": "North America ($980K)"
  }
}
```

**Executive Summary:**
July delivered strong performance with $2.4M in revenue from 47 closed deals, maintaining our $51K average deal size. North America led regional performance at $980K. Our 32% win rate positions us well for Q3 targets.

### Example 2:
**Input Data:**  
```json
{
  "type": "customer_metrics",
  "period": "Q2 2024",
  "metrics": {
    "churn_rate": "4.2%",
    "nps_score": 67,
    "support_tickets": 438,
    "avg_resolution_time": "2.1 days"
  }
}
```

**Executive Summary:**
Q2 customer health shows resilient performance with 4.2% churn and strong NPS of 67. Support efficiency improved with 438 tickets resolved in 2.1 days average, indicating healthy customer relationships.

## Your Task:
Generate a concise executive summary for the following input data:

**Input Data:**
```json
{{INPUT_DATA}}
```

**Executive Summary:**"""

    return template

def main():
    """Generate and save training examples."""
    print("🎯 Generating Training Examples for LLM Knowledge Summarizer...")
    
    # Generate examples
    examples = generate_training_examples()
    
    # Save in multiple formats
    json_path, jsonl_path, csv_path = save_training_examples(examples)
    
    # Create few-shot template
    template = create_few_shot_prompt_template()
    template_path = Path(__file__).parent / "generated_data" / "few_shot_prompt_template.txt"
    with open(template_path, 'w', encoding='utf-8') as f:
        f.write(template)
    
    print(f"   📝 Few-shot template: {template_path}")
    
    print("\n🎯 Usage Examples:")
    print("   📚 Few-shot prompting: Load template and replace {{INPUT_DATA}}")
    print("   🧠 Fine-tuning: Use JSONL file with input_data → executive_summary pairs")
    print("   📊 Evaluation: Use examples as reference summaries for BLEU/ROUGE scoring")
    
    return examples

if __name__ == "__main__":
    main()
