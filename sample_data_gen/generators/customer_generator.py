#!/usr/bin/env python3
"""
👥 AI-Powered Customer Data Generator
=====================================

Generates realistic customer data using Hugging Face models.
Creates customer profiles, churn analysis, support tickets, and CLV data with AI.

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

class AICustomerDataGenerator(AIDataGenerator):
    """AI-powered customer data generator."""
    
    def __init__(self):
        model_name = ModelManager.get_recommended_model("customer")
        super().__init__(model_name=model_name)
        
        # Customer-specific context
        self.customer_segments = {
            "Enterprise": {"clv": 500000, "churn_rate": 0.05, "satisfaction": 85},
            "SMB": {"clv": 50000, "churn_rate": 0.15, "satisfaction": 75},
            "Startup": {"clv": 15000, "churn_rate": 0.25, "satisfaction": 70},
            "Government": {"clv": 200000, "churn_rate": 0.08, "satisfaction": 80},
            "Education": {"clv": 30000, "churn_rate": 0.12, "satisfaction": 78}
        }
        
        self.products = [
            "ERP Suite", "CRM Premium", "Analytics Pro", "Cloud Storage",
            "Security Plus", "Backup Pro", "Collaboration Platform", "Integration Hub"
        ]
        
        self.customer_statuses = ["Active", "Churned", "At Risk", "Prospect"]
        
        self.acquisition_channels = [
            "Website", "Sales Team", "Partner", "Marketing Campaign", 
            "Referral", "Trade Show", "Cold Outreach", "Content Marketing"
        ]
        
        self.ticket_types = [
            "Technical Support", "Bug Report", "Feature Request", 
            "Billing", "Training", "Integration", "Account Management"
        ]
        
        self.ticket_priorities = ["Low", "Medium", "High", "Critical"]
        
        self.support_satisfaction_scale = [1, 2, 3, 4, 5]  # 1=Very Poor, 5=Excellent
    
    def generate_customer_feedback(self, customer_status: str, satisfaction: int) -> str:
        """Generate customer feedback using AI."""
        sentiment = "positive" if satisfaction > 75 else "negative" if satisfaction < 50 else "neutral"
        prompt = f"Generate brief customer feedback that is {sentiment} about our service:"
        
        generated = self.generate_text(prompt, max_length=80, temperature=0.7)
        feedback = generated[0].split('\n')[0].strip()
        
        return feedback[:100]
    
    def generate_support_ticket_description(self, ticket_type: str, product: str) -> str:
        """Generate support ticket description using AI."""
        prompt = f"Write a brief {ticket_type.lower()} support ticket description for {product}:"
        
        generated = self.generate_text(prompt, max_length=100, temperature=0.8)
        description = generated[0].split('\n')[0].strip()
        
        return description[:150]
    
    def calculate_churn_probability(self, segment: str, satisfaction: int, usage_score: float, 
                                  months_since_acquisition: int) -> float:
        """Calculate churn probability based on various factors."""
        base_churn = self.customer_segments[segment]["churn_rate"]
        
        # Adjust based on satisfaction
        satisfaction_factor = 1.0
        if satisfaction < 50:
            satisfaction_factor = 2.0
        elif satisfaction < 70:
            satisfaction_factor = 1.5
        elif satisfaction > 85:
            satisfaction_factor = 0.5
        
        # Adjust based on usage
        usage_factor = 1.0
        if usage_score < 30:
            usage_factor = 1.8
        elif usage_score < 50:
            usage_factor = 1.3
        elif usage_score > 80:
            usage_factor = 0.6
        
        # Adjust based on tenure (newer customers more likely to churn)
        tenure_factor = 1.0
        if months_since_acquisition < 6:
            tenure_factor = 1.5
        elif months_since_acquisition > 24:
            tenure_factor = 0.7
        
        final_churn_probability = base_churn * satisfaction_factor * usage_factor * tenure_factor
        return min(final_churn_probability, 0.95)  # Cap at 95%
    
    def calculate_clv(self, segment: str, monthly_value: float, churn_probability: float) -> float:
        """Calculate Customer Lifetime Value."""
        if churn_probability == 0:
            churn_probability = 0.01  # Avoid division by zero
        
        # Basic CLV formula: Monthly Value / Churn Rate
        base_clv = monthly_value / churn_probability
        
        # Apply segment multiplier
        segment_multipliers = {
            "Enterprise": 1.5,
            "Government": 1.3,
            "SMB": 1.0,
            "Education": 0.8,
            "Startup": 0.6
        }
        
        multiplier = segment_multipliers.get(segment, 1.0)
        return base_clv * multiplier
    
    def generate_usage_pattern(self, segment: str, status: str) -> Dict[str, float]:
        """Generate usage patterns based on segment and status."""
        base_usage = {
            "Enterprise": 85,
            "Government": 75,
            "SMB": 65,
            "Education": 55,
            "Startup": 45
        }
        
        usage_score = base_usage.get(segment, 60)
        
        # Adjust based on status
        if status == "Churned":
            usage_score *= random.uniform(0.1, 0.4)
        elif status == "At Risk":
            usage_score *= random.uniform(0.3, 0.6)
        elif status == "Active":
            usage_score *= random.uniform(0.8, 1.2)
        
        # Generate specific metrics
        return {
            "usage_score": min(100, max(0, usage_score)),
            "logins_per_month": int(usage_score * 0.8),
            "features_used": int(usage_score * 0.1),
            "api_calls_per_month": int(usage_score * 100)
        }
    
    def generate_data(self, num_records: int = 500) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """
        Generate synthetic customer data using AI.
        
        Args:
            num_records: Number of customer records to generate
            
        Returns:
            Tuple of (customer_data, support_tickets_data)
        """
        logger.info(f"👥 Generating {num_records} customer records using AI...")
        
        customer_data = []
        
        for i in range(num_records):
            # Basic identifiers
            customer_id = f"CUST-{i+1:05d}"
            
            # Generate AI-powered company and contact info
            company_name = self.generate_business_name()
            primary_contact = self.generate_person_name()
            
            # Business characteristics
            industry = random.choice(self.business_context["industries"])
            segment = random.choice(list(self.customer_segments.keys()))
            region = random.choice(self.business_context["regions"])
            
            # Product and acquisition
            primary_product = random.choice(self.products)
            acquisition_channel = random.choice(self.acquisition_channels)
            
            # Timeline
            acquisition_date = self.generate_date_range(1095, 30)  # 3 years ago to 1 month ago
            months_since_acquisition = (datetime.now() - acquisition_date).days / 30.44
            
            # Customer status determination
            base_churn_rate = self.customer_segments[segment]["churn_rate"]
            if random.random() < base_churn_rate:
                status = "Churned"
                churn_date = acquisition_date + timedelta(days=random.randint(30, 730))
            elif random.random() < 0.1:  # 10% at risk
                status = "At Risk"
                churn_date = None
            else:
                status = "Active"
                churn_date = None
            
            # Usage and satisfaction
            usage_pattern = self.generate_usage_pattern(segment, status)
            base_satisfaction = self.customer_segments[segment]["satisfaction"]
            satisfaction = max(0, min(100, base_satisfaction + random.randint(-20, 20)))
            
            # Monthly value calculation
            segment_base_values = {
                "Enterprise": random.uniform(10000, 50000),
                "Government": random.uniform(8000, 30000),
                "SMB": random.uniform(1000, 8000),
                "Education": random.uniform(500, 3000),
                "Startup": random.uniform(200, 2000)
            }
            monthly_value = segment_base_values[segment]
            
            # Calculate metrics
            churn_probability = self.calculate_churn_probability(
                segment, satisfaction, usage_pattern["usage_score"], months_since_acquisition
            )
            clv = self.calculate_clv(segment, monthly_value, churn_probability)
            
            # Total revenue calculation
            if status == "Churned":
                months_active = (churn_date - acquisition_date).days / 30.44
                total_revenue = monthly_value * months_active
            else:
                total_revenue = monthly_value * months_since_acquisition
            
            # Contact information
            email = self.generate_email(primary_contact, company_name)
            
            # Support tickets count
            tickets_per_month = {
                "Enterprise": 2.5, "Government": 2.0, "SMB": 1.0, 
                "Education": 0.8, "Startup": 0.5
            }
            expected_tickets = tickets_per_month[segment] * months_since_acquisition
            total_tickets = max(0, int(expected_tickets * random.uniform(0.5, 1.5)))
            
            # Generate customer feedback
            customer_feedback = self.generate_customer_feedback(status, satisfaction)
            
            record = {
                # Identifiers
                "customer_id": customer_id,
                "company_name": company_name,
                "primary_contact": primary_contact,
                "contact_email": email,
                
                # Business Information
                "industry": industry,
                "segment": segment,
                "region": region,
                "primary_product": primary_product,
                
                # Acquisition
                "acquisition_channel": acquisition_channel,
                "acquisition_date": acquisition_date.strftime("%Y-%m-%d"),
                "months_since_acquisition": round(months_since_acquisition, 1),
                
                # Status and Churn
                "status": status,
                "churn_date": churn_date.strftime("%Y-%m-%d") if churn_date else None,
                "churn_probability": round(churn_probability, 3),
                
                # Financial Metrics
                "monthly_value": round(monthly_value, 2),
                "total_revenue": round(total_revenue, 2),
                "clv": round(clv, 2),
                
                # Usage and Engagement
                "usage_score": round(usage_pattern["usage_score"], 1),
                "logins_per_month": usage_pattern["logins_per_month"],
                "features_used": usage_pattern["features_used"],
                "api_calls_per_month": usage_pattern["api_calls_per_month"],
                
                # Satisfaction and Support
                "satisfaction_score": satisfaction,
                "total_support_tickets": total_tickets,
                "customer_feedback": customer_feedback,
                
                # Time-based grouping
                "acquisition_month": acquisition_date.strftime("%Y-%m"),
                "acquisition_quarter": f"Q{((acquisition_date.month-1)//3)+1}-{acquisition_date.year}",
                "acquisition_year": acquisition_date.year
            }
            
            customer_data.append(record)
            
            # Progress logging
            if (i + 1) % 100 == 0:
                logger.info(f"Generated {i + 1}/{num_records} customer records...")
        
        df_customers = pd.DataFrame(customer_data)
        
        # Add calculated metrics
        df_customers = self._add_calculated_metrics(df_customers)
        
        # Generate detailed support tickets for a sample
        logger.info("🎫 Generating support tickets sample...")
        support_tickets = self._generate_support_tickets(df_customers.head(50))
        
        logger.info(f"✅ Successfully generated {len(df_customers)} customers and {len(support_tickets)} support tickets")
        return df_customers, support_tickets
    
    def _generate_support_tickets(self, customers_sample: pd.DataFrame) -> pd.DataFrame:
        """Generate detailed support tickets for a sample of customers."""
        tickets = []
        
        for _, customer in customers_sample.iterrows():
            num_tickets = min(10, customer['total_support_tickets'])  # Limit for sample
            
            for ticket_num in range(int(num_tickets)):
                ticket_id = f"TICK-{customer['customer_id']}-{ticket_num+1:03d}"
                
                # Ticket details
                ticket_type = random.choice(self.ticket_types)
                priority = random.choice(self.ticket_priorities)
                
                # Created date
                ticket_date = self.generate_date_range(
                    int(customer['months_since_acquisition'] * 30), 0
                )
                
                # Resolution time based on priority
                resolution_hours = {
                    "Critical": random.uniform(0.5, 4),
                    "High": random.uniform(2, 12),
                    "Medium": random.uniform(8, 48),
                    "Low": random.uniform(24, 120)
                }[priority]
                
                resolved_date = ticket_date + timedelta(hours=resolution_hours)
                
                # Status
                if resolved_date <= datetime.now():
                    ticket_status = "Resolved"
                else:
                    ticket_status = random.choice(["Open", "In Progress"])
                
                # AI-generated description
                description = self.generate_support_ticket_description(
                    ticket_type, customer['primary_product']
                )
                
                # Satisfaction rating (if resolved)
                if ticket_status == "Resolved":
                    satisfaction_rating = random.choice(self.support_satisfaction_scale)
                    if customer['status'] == "At Risk":
                        satisfaction_rating = min(satisfaction_rating, 3)
                else:
                    satisfaction_rating = None
                
                ticket = {
                    "ticket_id": ticket_id,
                    "customer_id": customer['customer_id'],
                    "company_name": customer['company_name'],
                    "ticket_type": ticket_type,
                    "priority": priority,
                    "status": ticket_status,
                    "description": description,
                    "created_date": ticket_date.strftime("%Y-%m-%d %H:%M"),
                    "resolved_date": resolved_date.strftime("%Y-%m-%d %H:%M") if ticket_status == "Resolved" else None,
                    "resolution_hours": round(resolution_hours, 2) if ticket_status == "Resolved" else None,
                    "satisfaction_rating": satisfaction_rating,
                    "customer_segment": customer['segment'],
                    "customer_monthly_value": customer['monthly_value']
                }
                
                tickets.append(ticket)
        
        return pd.DataFrame(tickets)
    
    def _add_calculated_metrics(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add calculated customer metrics to the DataFrame."""
        
        # Churn rate by segment
        churn_by_segment = df.groupby('segment')['status'].apply(
            lambda x: (x == 'Churned').mean() * 100
        ).round(1)
        churn_by_segment.name = 'segment_churn_rate'
        df = df.merge(churn_by_segment, left_on='segment', right_index=True, how='left')
        
        # Average CLV by segment
        clv_by_segment = df.groupby('segment')['clv'].mean().round(2)
        clv_by_segment.name = 'segment_avg_clv'
        df = df.merge(clv_by_segment, left_on='segment', right_index=True, how='left')
        
        # Support ticket rate (tickets per month)
        df['support_ticket_rate'] = (df['total_support_tickets'] / df['months_since_acquisition']).round(2)
        df['support_ticket_rate'] = df['support_ticket_rate'].replace([np.inf, -np.inf], 0)
        
        # Customer health score
        df['health_score'] = (
            (df['satisfaction_score'] * 0.4) + 
            (df['usage_score'] * 0.4) + 
            ((5 - df['support_ticket_rate'].clip(0, 5)) / 5 * 100 * 0.2)
        ).round(1)
        
        # Risk categorization
        df['risk_category'] = pd.cut(
            df['health_score'],
            bins=[0, 40, 60, 80, 100],
            labels=['High Risk', 'Medium Risk', 'Low Risk', 'Healthy']
        )
        
        # Revenue potential (remaining CLV)
        df['remaining_clv'] = (df['clv'] - df['total_revenue']).round(2)
        df['remaining_clv'] = df['remaining_clv'].clip(lower=0)
        
        return df


def main():
    """Test the AI customer data generator."""
    print("👥 Testing AI Customer Data Generator...")
    
    # Initialize generator
    generator = AICustomerDataGenerator()
    
    print(f"🖥️  Using device: {generator.device}")
    print(f"🤖 Model: {generator.model_name}")
    
    # Generate test data
    print("\n👥 Generating customer data...")
    customer_data, support_tickets = generator.generate_data(50)
    
    print(f"\n✅ Generated {len(customer_data)} customers")
    print(f"🎫 Generated {len(support_tickets)} support tickets")
    print(f"📋 Customer columns: {list(customer_data.columns)}")
    
    # Show sample data
    print(f"\n🔍 Sample customers:")
    sample_cols = ['company_name', 'segment', 'status', 'monthly_value', 'health_score', 'churn_probability']
    print(customer_data[sample_cols].head(3).to_string())
    
    # Show metrics
    print(f"\n📊 Customer Summary by Segment:")
    segment_summary = customer_data.groupby('segment').agg({
        'customer_id': 'count',
        'segment_churn_rate': 'first',
        'segment_avg_clv': 'first',
        'satisfaction_score': 'mean'
    }).round(2)
    segment_summary.columns = ['Customer Count', 'Churn Rate (%)', 'Avg CLV ($)', 'Avg Satisfaction']
    print(segment_summary)
    
    # Save sample data
    generator.save_data(customer_data, "customer_data_sample.csv")
    generator.save_data(support_tickets, "support_tickets_sample.csv")


if __name__ == "__main__":
    main()
