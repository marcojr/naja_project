#!/usr/bin/env python3
"""
💼 AI-Powered Sales Data Generator
==================================

Generates realistic sales pipeline data using Hugging Face models.
Creates lead data, opportunities, deals, and performance metrics with AI.

Author: LLM Knowledge Summarizer Team
Date: 2025-08-06
"""

import pandas as pd
import numpy as np
import random
from datetime import datetime, timedelta
from typing import Dict, List, Any, Tuple
import logging

from .base_generator import AIDataGenerator, ModelManager

logger = logging.getLogger(__name__)

class AISalesDataGenerator(AIDataGenerator):
    """AI-powered sales data generator."""
    
    def __init__(self):
        model_name = ModelManager.get_recommended_model("sales")
        super().__init__(model_name=model_name)
        
        # Sales-specific context
        self.sales_stages = [
            "Lead", "Qualified", "Proposal", "Negotiation", 
            "Closed Won", "Closed Lost"
        ]
        
        self.lead_sources = [
            "Website", "Cold Outreach", "Referral", "Trade Show",
            "Partner", "Marketing Campaign", "Social Media", "Content Marketing"
        ]
        
        self.product_categories = [
            "Software", "Hardware", "Services", "Training",
            "Support", "Integration", "Analytics", "Security"
        ]
        
        self.deal_sizes = {
            "Startup": {"min": 1000, "max": 25000},
            "SMB": {"min": 5000, "max": 50000},
            "Mid-Market": {"min": 25000, "max": 250000},
            "Enterprise": {"min": 100000, "max": 1000000}
        }
        
        self.regions = [
            "North America", "Europe", "Asia Pacific", 
            "Latin America", "Middle East", "Africa"
        ]
    
    def generate_sales_rep_name(self) -> str:
        """Generate realistic sales rep name using AI."""
        prompt = "Generate a professional sales representative name:"
        
        generated = self.generate_text(prompt, max_length=30, temperature=0.7)
        name = generated[0].split('\n')[0].strip().replace('"', '').replace("'", "")
        
        # Fallback if generation fails
        if len(name.split()) < 2 or len(name) > 30:
            first_names = ["Alex", "Jordan", "Taylor", "Morgan", "Casey", "Riley", "Cameron", "Quinn"]
            last_names = ["Anderson", "Johnson", "Smith", "Williams", "Brown", "Davis", "Miller", "Wilson"]
            name = f"{random.choice(first_names)} {random.choice(last_names)}"
        
        return name
    
    def generate_product_name(self, category: str) -> str:
        """Generate product name using AI."""
        prompt = f"Generate a professional {category.lower()} product name for business:"
        
        generated = self.generate_text(prompt, max_length=40, temperature=0.8)
        product = generated[0].split('\n')[0].strip().replace('"', '').replace("'", "")
        
        # Clean and validate
        if len(product) < 3 or len(product) > 50:
            # Fallback naming
            prefixes = {
                "Software": ["Pro", "Enterprise", "Cloud", "Smart"],
                "Hardware": ["Elite", "Professional", "Advanced", "Premium"],
                "Services": ["Managed", "Professional", "Expert", "Premium"],
                "Training": ["Certified", "Professional", "Advanced", "Expert"]
            }
            suffixes = {
                "Software": ["Suite", "Platform", "Solution", "System"],
                "Hardware": ["System", "Device", "Equipment", "Infrastructure"],
                "Services": ["Services", "Support", "Consulting", "Management"],
                "Training": ["Training", "Certification", "Workshop", "Program"]
            }
            
            prefix = random.choice(prefixes.get(category, ["Business"]))
            suffix = random.choice(suffixes.get(category, ["Solution"]))
            product = f"{prefix} {suffix}"
        
        return product
    
    def generate_deal_description(self, company: str, product: str) -> str:
        """Generate deal description using AI."""
        prompt = f"Write a brief sales opportunity description for {company} interested in {product}:"
        
        generated = self.generate_text(prompt, max_length=100, temperature=0.7)
        description = generated[0].split('\n')[0].strip()
        
        return description[:150]
    
    def calculate_close_probability(self, stage: str, days_in_pipeline: int) -> float:
        """Calculate close probability based on stage and time."""
        stage_probabilities = {
            "Lead": 0.05,
            "Qualified": 0.15,
            "Proposal": 0.35,
            "Negotiation": 0.65,
            "Closed Won": 1.0,
            "Closed Lost": 0.0
        }
        
        base_prob = stage_probabilities.get(stage, 0.1)
        
        # Adjust based on time in pipeline
        if days_in_pipeline > 180:
            base_prob *= 0.7  # Older deals less likely
        elif days_in_pipeline > 90:
            base_prob *= 0.85
        
        return min(base_prob, 1.0)
    
    def generate_sales_activities(self, deal_stage: str, days_in_pipeline: int) -> Dict[str, int]:
        """Generate sales activities based on deal characteristics."""
        activity_patterns = {
            "Lead": {"calls": 2, "emails": 5, "meetings": 0, "demos": 0},
            "Qualified": {"calls": 4, "emails": 8, "meetings": 1, "demos": 1},
            "Proposal": {"calls": 6, "emails": 12, "meetings": 3, "demos": 2},
            "Negotiation": {"calls": 8, "emails": 15, "meetings": 5, "demos": 1},
            "Closed Won": {"calls": 10, "emails": 20, "meetings": 6, "demos": 3},
            "Closed Lost": {"calls": 5, "emails": 10, "meetings": 2, "demos": 1}
        }
        
        base_activities = activity_patterns.get(deal_stage, {"calls": 3, "emails": 6, "meetings": 1, "demos": 1})
        
        # Scale by time in pipeline
        time_multiplier = max(1, days_in_pipeline / 30)
        
        activities = {}
        for activity, count in base_activities.items():
            activities[activity] = int(count * time_multiplier * random.uniform(0.7, 1.3))
        
        return activities
    
    def generate_data(self, num_records: int = 1000) -> pd.DataFrame:
        """
        Generate synthetic sales data using AI.
        
        Args:
            num_records: Number of sales records to generate
            
        Returns:
            DataFrame with sales data
        """
        logger.info(f"🎯 Generating {num_records} sales records using AI...")
        
        data = []
        
        for i in range(num_records):
            # Basic identifiers
            lead_id = f"LEAD-{i+1:06d}"
            opportunity_id = f"OPP-{i+1:06d}"
            
            # Generate AI-powered company and contact info
            company_name = self.generate_business_name()
            contact_name = self.generate_person_name()
            sales_rep = self.generate_sales_rep_name()
            
            # Business characteristics
            industry = random.choice(self.business_context["industries"])
            company_size = random.choice(self.business_context["company_sizes"])
            region = random.choice(self.regions)
            
            # Product information
            product_category = random.choice(self.product_categories)
            product_name = self.generate_product_name(product_category)
            
            # Deal timeline
            created_date = self.generate_date_range(365, 30)
            stage = random.choice(self.sales_stages)
            
            # Calculate deal timeline
            if stage in ["Closed Won", "Closed Lost"]:
                closed_date = created_date + timedelta(days=random.randint(30, 180))
                days_in_pipeline = (closed_date - created_date).days
            else:
                closed_date = None
                days_in_pipeline = (datetime.now() - created_date).days
            
            # Deal value based on company size
            size_range = self.deal_sizes[company_size]
            deal_value = random.uniform(size_range["min"], size_range["max"])
            
            # AI-generated deal description
            deal_description = self.generate_deal_description(company_name, product_name)
            
            # Calculate metrics
            close_probability = self.calculate_close_probability(stage, days_in_pipeline)
            weighted_value = deal_value * close_probability
            
            # Generate activities
            activities = self.generate_sales_activities(stage, days_in_pipeline)
            
            # Lead source and attribution
            lead_source = random.choice(self.lead_sources)
            
            # Contact information
            email = self.generate_email(contact_name, company_name)
            
            # Revenue and commission
            if stage == "Closed Won":
                actual_revenue = deal_value * random.uniform(0.9, 1.1)  # Some variation
                commission = actual_revenue * 0.05  # 5% commission
            else:
                actual_revenue = 0
                commission = 0
            
            # Monthly and quarterly tracking
            month_created = created_date.strftime("%Y-%m")
            quarter_created = f"Q{((created_date.month-1)//3)+1}-{created_date.year}"
            
            record = {
                # Identifiers
                "lead_id": lead_id,
                "opportunity_id": opportunity_id,
                
                # Company and Contact
                "company_name": company_name,
                "contact_name": contact_name,
                "contact_email": email,
                "industry": industry,
                "company_size": company_size,
                "region": region,
                
                # Sales Rep
                "sales_rep": sales_rep,
                
                # Product
                "product_category": product_category,
                "product_name": product_name,
                "deal_description": deal_description,
                
                # Deal Information
                "deal_value": round(deal_value, 2),
                "stage": stage,
                "lead_source": lead_source,
                "close_probability": round(close_probability, 3),
                "weighted_value": round(weighted_value, 2),
                
                # Timeline
                "created_date": created_date.strftime("%Y-%m-%d"),
                "closed_date": closed_date.strftime("%Y-%m-%d") if closed_date else None,
                "days_in_pipeline": days_in_pipeline,
                
                # Activities
                "total_calls": activities["calls"],
                "total_emails": activities["emails"],
                "total_meetings": activities["meetings"],
                "total_demos": activities["demos"],
                "total_activities": sum(activities.values()),
                
                # Revenue
                "actual_revenue": round(actual_revenue, 2),
                "commission_earned": round(commission, 2),
                
                # Time-based grouping
                "month_created": month_created,
                "quarter_created": quarter_created,
                "year_created": created_date.year
            }
            
            data.append(record)
            
            # Progress logging
            if (i + 1) % 100 == 0:
                logger.info(f"Generated {i + 1}/{num_records} sales records...")
        
        df = pd.DataFrame(data)
        
        # Add calculated metrics
        df = self._add_calculated_metrics(df)
        
        logger.info(f"✅ Successfully generated {len(df)} sales records")
        return df
    
    def _add_calculated_metrics(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add calculated sales metrics to the DataFrame."""
        
        # Win rate by sales rep
        rep_win_rates = df.groupby('sales_rep')['stage'].apply(
            lambda x: (x == 'Closed Won').mean() * 100
        ).round(1)
        rep_win_rates.name = 'rep_win_rate'
        df = df.merge(rep_win_rates, left_on='sales_rep', right_index=True, how='left')
        
        # Average deal size by industry
        industry_avg_deal = df.groupby('industry')['deal_value'].mean().round(2)
        industry_avg_deal.name = 'industry_avg_deal_size'
        df = df.merge(industry_avg_deal, left_on='industry', right_index=True, how='left')
        
        # Activity efficiency (deal value per activity)
        df['activity_efficiency'] = (df['deal_value'] / df['total_activities']).round(2)
        df['activity_efficiency'] = df['activity_efficiency'].replace([np.inf, -np.inf], 0)
        
        # Sales velocity (deal value / days in pipeline)
        df['sales_velocity'] = (df['deal_value'] / df['days_in_pipeline']).round(2)
        df['sales_velocity'] = df['sales_velocity'].replace([np.inf, -np.inf], 0)
        
        # Pipeline health score
        df['pipeline_health_score'] = (
            (df['close_probability'] * 40) +
            (np.minimum(df['total_activities'] / 10, 1) * 30) +
            (np.minimum(100 - df['days_in_pipeline'], 100) / 100 * 30)
        ).round(1)
        
        # Lead conversion indicators
        df['is_qualified'] = df['stage'].isin(['Qualified', 'Proposal', 'Negotiation', 'Closed Won'])
        df['is_opportunity'] = df['stage'].isin(['Proposal', 'Negotiation', 'Closed Won'])
        df['is_closed'] = df['stage'].isin(['Closed Won', 'Closed Lost'])
        
        return df


def main():
    """Test the AI sales data generator."""
    print("💼 Testing AI Sales Data Generator...")
    
    # Initialize generator
    generator = AISalesDataGenerator()
    
    print(f"🖥️  Using device: {generator.device}")
    print(f"🤖 Model: {generator.model_name}")
    
    # Generate test data
    print("\n🎯 Generating sales data...")
    sales_data = generator.generate_data(50)
    
    print(f"\n✅ Generated {len(sales_data)} sales records")
    print(f"📋 Columns: {list(sales_data.columns)}")
    
    # Show sample data
    print(f"\n🔍 Sample records:")
    sample_cols = ['company_name', 'product_name', 'stage', 'deal_value', 'sales_rep', 'close_probability']
    print(sales_data[sample_cols].head(3).to_string())
    
    # Show metrics
    print(f"\n📊 Sales Summary:")
    stage_summary = sales_data.groupby('stage').agg({
        'opportunity_id': 'count',
        'deal_value': 'sum',
        'weighted_value': 'sum'
    }).round(2)
    stage_summary.columns = ['Count', 'Total Deal Value', 'Weighted Pipeline']
    print(stage_summary)
    
    # Save sample data
    generator.save_data(sales_data, "sales_data_sample.csv")


if __name__ == "__main__":
    main()
