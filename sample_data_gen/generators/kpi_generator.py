#!/usr/bin/env python3
"""
📊 AI-Powered KPI Data Generator
=================================

Generates realistic KPI and metrics data across business departments using optimized templates.
"""

import logging
import random
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, Any, List

from .base_generator import AIDataGenerator, ModelManager

logger = logging.getLogger(__name__)

class AIKPIDataGenerator(AIDataGenerator):
    """AI-powered KPI data generator with template optimization."""
    
    def __init__(self):
        model_name = ModelManager.get_recommended_model("kpi")
        super().__init__(model_name=model_name)
        
        # Pre-defined KPI descriptions for speed
        self.kpi_descriptions = {
            "Monthly Recurring Revenue": "Measures consistent monthly revenue from subscriptions",
            "Customer Acquisition Cost": "Cost to acquire each new customer",
            "Conversion Rate": "Percentage of leads that convert to customers",
            "Average Deal Size": "Average monetary value of closed deals",
            "Sales Cycle Length": "Average time from lead to closed deal",
            "Pipeline Coverage": "Ratio of pipeline value to sales targets",
            "Lead Generation Rate": "Number of qualified leads per period",
            "Cost Per Lead": "Average cost to generate each lead",
            "Website Traffic": "Total unique website visits",
            "Email Open Rate": "Percentage of emails opened",
            "Social Media Engagement": "Rate of social media interactions",
            "Marketing ROI": "Return on investment for marketing",
            "Customer Satisfaction": "Overall customer satisfaction score",
            "Net Promoter Score": "Customer likelihood to recommend",
            "Customer Retention Rate": "Percentage of customers retained",
            "Support Ticket Resolution": "Average time to resolve tickets",
            "Customer Lifetime Value": "Total expected customer revenue",
            "Churn Rate": "Percentage of customers lost",
            "System Uptime": "Percentage of time systems operational",
            "Page Load Speed": "Average web page load time",
            "Security Incidents": "Number of security breaches",
            "Code Deployment Frequency": "How often code is deployed",
            "Bug Resolution Time": "Average time to fix bugs",
            "API Response Time": "Average API response time",
            "Employee Satisfaction": "Overall employee satisfaction",
            "Employee Turnover Rate": "Percentage of employees leaving",
            "Time to Hire": "Average time to fill positions",
            "Training Completion Rate": "Training completion percentage",
            "Absenteeism Rate": "Percentage of missed work days",
            "Internal Promotion Rate": "Internal position fill rate",
            "Monthly Revenue Growth": "Month-over-month revenue growth",
            "Operating Margin": "Operating profit percentage",
            "Cash Flow": "Net cash from operations",
            "Accounts Receivable Days": "Days to collect invoices",
            "Budget Variance": "Deviation from planned budget",
            "Cost Per Acquisition": "Total customer acquisition cost"
        }
        
        # Performance insights templates
        self.insight_templates = [
            "Performance {status} target due to {reason}",
            "Trending {trend} with {direction} indicators",
            "Results {comparison} expectations this period"
        ]
        
        self.reasons = {
            "above": ["strong market performance", "process improvements", "team excellence"],
            "below": ["market challenges", "resource constraints", "external factors"]
        }
        
        # KPI definitions
        self.kpi_categories = {
            "Sales": {
                "Monthly Recurring Revenue": {"target": 100000, "unit": "USD", "trend": "increasing"},
                "Customer Acquisition Cost": {"target": 500, "unit": "USD", "trend": "decreasing"},
                "Conversion Rate": {"target": 15, "unit": "%", "trend": "increasing"},
                "Average Deal Size": {"target": 5000, "unit": "USD", "trend": "increasing"},
                "Sales Cycle Length": {"target": 30, "unit": "days", "trend": "decreasing"},
                "Pipeline Coverage": {"target": 3.0, "unit": "ratio", "trend": "increasing"}
            },
            "Marketing": {
                "Lead Generation Rate": {"target": 200, "unit": "leads", "trend": "increasing"},
                "Cost Per Lead": {"target": 100, "unit": "USD", "trend": "decreasing"},
                "Website Traffic": {"target": 10000, "unit": "visits", "trend": "increasing"},
                "Email Open Rate": {"target": 25, "unit": "%", "trend": "increasing"},
                "Social Media Engagement": {"target": 5, "unit": "%", "trend": "increasing"},
                "Marketing ROI": {"target": 300, "unit": "%", "trend": "increasing"}
            },
            "Customer Success": {
                "Customer Satisfaction": {"target": 85, "unit": "score", "trend": "increasing"},
                "Net Promoter Score": {"target": 50, "unit": "score", "trend": "increasing"},
                "Customer Retention Rate": {"target": 90, "unit": "%", "trend": "increasing"},
                "Support Ticket Resolution": {"target": 24, "unit": "hours", "trend": "decreasing"},
                "Customer Lifetime Value": {"target": 50000, "unit": "USD", "trend": "increasing"},
                "Churn Rate": {"target": 5, "unit": "%", "trend": "decreasing"}
            },
            "Technology": {
                "System Uptime": {"target": 99.9, "unit": "%", "trend": "increasing"},
                "Page Load Speed": {"target": 2, "unit": "seconds", "trend": "decreasing"},
                "Security Incidents": {"target": 0, "unit": "count", "trend": "decreasing"},
                "Code Deployment Frequency": {"target": 20, "unit": "per month", "trend": "increasing"},
                "Bug Resolution Time": {"target": 48, "unit": "hours", "trend": "decreasing"},
                "API Response Time": {"target": 200, "unit": "ms", "trend": "decreasing"}
            },
            "HR": {
                "Employee Satisfaction": {"target": 80, "unit": "score", "trend": "increasing"},
                "Employee Turnover Rate": {"target": 10, "unit": "%", "trend": "decreasing"},
                "Time to Hire": {"target": 30, "unit": "days", "trend": "decreasing"},
                "Training Completion Rate": {"target": 95, "unit": "%", "trend": "increasing"},
                "Absenteeism Rate": {"target": 3, "unit": "%", "trend": "decreasing"},
                "Internal Promotion Rate": {"target": 25, "unit": "%", "trend": "increasing"}
            },
            "Finance": {
                "Monthly Revenue Growth": {"target": 15, "unit": "%", "trend": "increasing"},
                "Operating Margin": {"target": 20, "unit": "%", "trend": "increasing"},
                "Cash Flow": {"target": 500000, "unit": "USD", "trend": "increasing"},
                "Accounts Receivable Days": {"target": 30, "unit": "days", "trend": "decreasing"},
                "Budget Variance": {"target": 5, "unit": "%", "trend": "decreasing"},
                "Cost Per Acquisition": {"target": 200, "unit": "USD", "trend": "decreasing"}
            }
        }
        
        self.performance_levels = ["Excellent", "Good", "Fair", "Poor", "Critical"]
        self.trend_directions = ["Improving", "Stable", "Declining"]
    
    def generate_data(self, months: int = 12, current_date: datetime = None) -> pd.DataFrame:
        """Generate KPI data using template optimization."""
        if current_date is None:
            current_date = datetime.now()
            
        logger.info(f"📊 Generating {months} months of KPI data using template optimization...")
        
        records = []
        
        for month_offset in range(months):
            month_date = current_date - timedelta(days=30 * month_offset)
            month_year = month_date.strftime("%Y-%m")
            
            for department, kpis in self.kpi_categories.items():
                for kpi_name, kpi_info in kpis.items():
                    target = kpi_info["target"]
                    trend_type = kpi_info["trend"]
                    
                    # Generate realistic value
                    if trend_type == "increasing":
                        variance = random.uniform(-0.2, 0.3)
                    elif trend_type == "decreasing":
                        variance = random.uniform(-0.3, 0.2)
                    else:
                        variance = random.uniform(-0.1, 0.1)
                    
                    current_value = target * (1 + variance)
                    
                    # Ensure positive values where needed
                    if kpi_name == "Security Incidents" and current_value < 0:
                        current_value = random.randint(0, 2)
                    
                    # Generate trend
                    trend_status = random.choice(self.trend_directions)
                    
                    # Performance calculation
                    if target != 0:
                        achievement_ratio = current_value / target
                        base_score = min(achievement_ratio * 100, 150)
                    else:
                        base_score = 100 if current_value >= 0 else 0
                    
                    trend_adjustment = {"Improving": 10, "Stable": 0, "Declining": -10}
                    performance_score = max(0, min(base_score + trend_adjustment.get(trend_status, 0), 150))
                    
                    # Performance level
                    if performance_score >= 120:
                        performance_level = "Excellent"
                    elif performance_score >= 100:
                        performance_level = "Good"
                    elif performance_score >= 80:
                        performance_level = "Fair"
                    elif performance_score >= 60:
                        performance_level = "Poor"
                    else:
                        performance_level = "Critical"
                    
                    # Generate insight using templates
                    status = "above" if current_value > target else "below"
                    direction = "positive" if trend_status == "Improving" else "negative" if trend_status == "Declining" else "stable"
                    comparison = "exceed" if current_value > target else "fall short of"
                    
                    template = random.choice(self.insight_templates)
                    reason = random.choice(self.reasons.get(status, ["market conditions"]))
                    
                    performance_insight = template.format(
                        status=status,
                        trend=trend_status.lower(),
                        direction=direction,
                        comparison=comparison,
                        reason=reason
                    )
                    
                    variance_val = current_value - target
                    variance_percent = (variance_val / target * 100) if target != 0 else 0
                    
                    record = {
                        "month": month_year,
                        "date": month_date.strftime("%Y-%m-%d"),
                        "department": department,
                        "kpi_name": kpi_name,
                        "kpi_id": f"{department.upper()[:3]}-{kpi_name.replace(' ', '')[:10]}",
                        "current_value": round(current_value, 2),
                        "target_value": target,
                        "unit": kpi_info["unit"],
                        "variance": round(variance_val, 2),
                        "variance_percent": round(variance_percent, 1),
                        "performance_score": performance_score,
                        "performance_level": performance_level,
                        "trend_direction": random.choice(self.trend_directions),
                        "trend_status": trend_status,
                        "kpi_description": self.kpi_descriptions.get(kpi_name, f"Metric for {kpi_name}"),
                        "performance_insight": performance_insight,
                        "is_target_met": current_value >= target if trend_type == "increasing" else current_value <= target,
                        "performance_category": "Leading" if random.random() > 0.3 else "Lagging",
                        "business_impact": random.choice(["High", "Medium", "Low"]),
                        "measurement_frequency": random.choice(["Daily", "Weekly", "Monthly"]),
                        "data_source": random.choice(["CRM", "Analytics", "Survey", "Financial System"]),
                        "quarter": f"Q{((month_date.month - 1) // 3) + 1}-{month_date.year}",
                        "year": month_date.year,
                        "week_of_year": month_date.isocalendar()[1],
                        "days_since_target_set": random.randint(30, 365)
                    }
                    
                    records.append(record)
        
        df = pd.DataFrame(records)
        logger.info(f"✅ Successfully generated {len(df)} KPI records with template optimization")
        
        return df
