#!/usr/bin/env python3
"""
💰 AI-Powered Financial Data Generator
=======================================

Generates realistic financial data using Hugging Face models.
Creates P&L statements, budget vs actual, cash flow, and financial metrics with AI.

Author: LLM Knowledge Summarizer Team
Date: 2025-08-06
"""

import pandas as pd
import numpy as np
import random
from datetime import datetime, timedelta
from typing import Dict, List, Any
import logging

from .base_generator import AIDataGenerator, ModelManager

logger = logging.getLogger(__name__)

class AIFinancialDataGenerator(AIDataGenerator):
    """AI-powered financial data generator."""
    
    def __init__(self):
        model_name = ModelManager.get_recommended_model("financial")
        super().__init__(model_name=model_name)
        
        # Financial structure
        self.revenue_categories = {
            "Product Revenue": {"base": 800000, "growth": 0.05, "seasonality": 0.1},
            "Service Revenue": {"base": 400000, "growth": 0.08, "seasonality": 0.05},
            "Consulting Revenue": {"base": 200000, "growth": 0.12, "seasonality": 0.15},
            "Subscription Revenue": {"base": 600000, "growth": 0.15, "seasonality": 0.03},
            "License Revenue": {"base": 300000, "growth": 0.02, "seasonality": 0.08}
        }
        
        self.expense_categories = {
            "Cost of Goods Sold": {"base": 320000, "type": "variable", "margin": 0.4},
            "Salaries & Benefits": {"base": 480000, "type": "fixed", "growth": 0.06},
            "Marketing & Advertising": {"base": 120000, "type": "variable", "margin": 0.15},
            "Research & Development": {"base": 200000, "type": "fixed", "growth": 0.10},
            "Sales & Commission": {"base": 80000, "type": "variable", "margin": 0.05},
            "General & Administrative": {"base": 100000, "type": "fixed", "growth": 0.04},
            "Technology & Infrastructure": {"base": 60000, "type": "fixed", "growth": 0.08},
            "Professional Services": {"base": 40000, "type": "fixed", "growth": 0.05},
            "Rent & Facilities": {"base": 72000, "type": "fixed", "growth": 0.03},
            "Insurance": {"base": 24000, "type": "fixed", "growth": 0.04}
        }
        
        self.cost_centers = [
            "Sales", "Marketing", "Engineering", "Customer Success",
            "HR", "Finance", "Operations", "Legal", "IT"
        ]
        
        self.currencies = ["USD", "EUR", "GBP", "CAD", "AUD"]
        
        self.budget_variance_reasons = [
            "Market expansion", "Seasonal demand", "New product launch",
            "Economic conditions", "Competitive pressure", "Operational efficiency",
            "Strategic investment", "Regulatory changes", "Technology upgrade"
        ]
    
    def generate_budget_variance_explanation(self, category: str, variance_pct: float) -> str:
        """Generate explanation for budget variance using AI."""
        direction = "higher" if variance_pct > 0 else "lower"
        prompt = f"Explain why {category} is {direction} than budget by {abs(variance_pct):.1f}%:"
        
        generated = self.generate_text(prompt, max_length=80, temperature=0.7)
        explanation = generated[0].split('\n')[0].strip()
        
        return explanation[:100]
    
    def generate_financial_commentary(self, category: str, amount: float, growth: float) -> str:
        """Generate financial commentary using AI."""
        trend = "increased" if growth > 0 else "decreased"
        prompt = f"Write brief financial commentary: {category} {trend} by {abs(growth):.1f}% to ${amount:,.0f}:"
        
        generated = self.generate_text(prompt, max_length=100, temperature=0.6)
        commentary = generated[0].split('\n')[0].strip()
        
        return commentary[:150]
    
    def calculate_seasonality_factor(self, month: int, category: str) -> float:
        """Calculate seasonality factor for a given month and category."""
        seasonality_base = self.revenue_categories.get(category, {}).get("seasonality", 0)
        
        # Q4 typically stronger for B2B
        if month in [10, 11, 12]:
            return 1 + seasonality_base
        # Q1 typically weaker
        elif month in [1, 2]:
            return 1 - seasonality_base
        # Summer months variable
        elif month in [6, 7, 8]:
            return 1 + (seasonality_base * 0.5)
        else:
            return 1.0
    
    def generate_monthly_revenue(self, base_amount: float, growth_rate: float, 
                                month: int, category: str) -> float:
        """Generate monthly revenue with growth and seasonality."""
        # Apply annual growth (distributed monthly)
        monthly_growth = (1 + growth_rate) ** (1/12) - 1
        growth_factor = (1 + monthly_growth) ** month
        
        # Apply seasonality
        seasonality_factor = self.calculate_seasonality_factor(month % 12 + 1, category)
        
        # Add some randomness
        random_factor = random.uniform(0.9, 1.1)
        
        return base_amount * growth_factor * seasonality_factor * random_factor / 12
    
    def generate_monthly_expense(self, base_amount: float, expense_type: str, 
                               total_revenue: float, month: int) -> float:
        """Generate monthly expense based on type."""
        expense_info = self.expense_categories.get(expense_type, {})
        
        if expense_info.get("type") == "variable":
            # Variable costs scale with revenue
            margin = expense_info.get("margin", 0.1)
            return total_revenue * margin * random.uniform(0.8, 1.2)
        else:
            # Fixed costs with growth
            growth_rate = expense_info.get("growth", 0.05)
            monthly_growth = (1 + growth_rate) ** (1/12) - 1
            growth_factor = (1 + monthly_growth) ** month
            
            return (base_amount * growth_factor / 12) * random.uniform(0.95, 1.05)
    
    def generate_data(self, num_months: int = 24) -> Dict[str, pd.DataFrame]:
        """
        Generate comprehensive financial data using AI.
        
        Args:
            num_months: Number of months to generate data for
            
        Returns:
            Dictionary containing different financial datasets
        """
        logger.info(f"💰 Generating {num_months} months of financial data using AI...")
        
        # Generate monthly P&L data
        pnl_data = []
        budget_data = []
        cash_flow_data = []
        
        start_date = datetime.now() - timedelta(days=num_months * 30)
        
        for month in range(num_months):
            current_date = start_date + timedelta(days=month * 30)
            month_year = current_date.strftime("%Y-%m")
            
            # Generate revenue
            total_revenue = 0
            revenue_breakdown = {}
            
            for category, info in self.revenue_categories.items():
                monthly_revenue = self.generate_monthly_revenue(
                    info["base"], info["growth"], month, category
                )
                revenue_breakdown[category] = monthly_revenue
                total_revenue += monthly_revenue
            
            # Generate expenses
            total_expenses = 0
            expense_breakdown = {}
            
            for category, info in self.expense_categories.items():
                monthly_expense = self.generate_monthly_expense(
                    info["base"], category, total_revenue, month
                )
                expense_breakdown[category] = monthly_expense
                total_expenses += monthly_expense
            
            # Calculate key metrics
            gross_profit = total_revenue - expense_breakdown.get("Cost of Goods Sold", 0)
            ebitda = total_revenue - total_expenses + expense_breakdown.get("Depreciation", 0)
            net_income = total_revenue - total_expenses
            
            # P&L record
            pnl_record = {
                "month": month_year,
                "date": current_date.strftime("%Y-%m-%d"),
                "total_revenue": round(total_revenue, 2),
                "gross_profit": round(gross_profit, 2),
                "total_expenses": round(total_expenses, 2),
                "ebitda": round(ebitda, 2),
                "net_income": round(net_income, 2),
                "gross_margin": round((gross_profit / total_revenue) * 100, 1) if total_revenue > 0 else 0,
                "ebitda_margin": round((ebitda / total_revenue) * 100, 1) if total_revenue > 0 else 0,
                "net_margin": round((net_income / total_revenue) * 100, 1) if total_revenue > 0 else 0
            }
            
            # Add revenue breakdown
            for category, amount in revenue_breakdown.items():
                pnl_record[f"revenue_{category.lower().replace(' ', '_')}"] = round(amount, 2)
            
            # Add expense breakdown
            for category, amount in expense_breakdown.items():
                pnl_record[f"expense_{category.lower().replace(' ', '_').replace('&', 'and')}"] = round(amount, 2)
            
            pnl_data.append(pnl_record)
            
            # Budget vs Actual data
            for category in list(self.revenue_categories.keys()) + list(self.expense_categories.keys()):
                actual_amount = revenue_breakdown.get(category, expense_breakdown.get(category, 0))
                budget_amount = actual_amount * random.uniform(0.8, 1.2)  # Simulate budget variance
                variance = actual_amount - budget_amount
                variance_pct = (variance / budget_amount * 100) if budget_amount != 0 else 0
                
                # Generate AI explanation for significant variances
                explanation = ""
                if abs(variance_pct) > 10:
                    explanation = self.generate_budget_variance_explanation(category, variance_pct)
                
                budget_record = {
                    "month": month_year,
                    "category": category,
                    "category_type": "Revenue" if category in self.revenue_categories else "Expense",
                    "budget_amount": round(budget_amount, 2),
                    "actual_amount": round(actual_amount, 2),
                    "variance": round(variance, 2),
                    "variance_percent": round(variance_pct, 1),
                    "variance_explanation": explanation,
                    "cost_center": random.choice(self.cost_centers)
                }
                budget_data.append(budget_record)
            
            # Cash flow data
            operating_cash_flow = net_income + random.uniform(10000, 50000)  # Add back depreciation, etc.
            investing_cash_flow = random.uniform(-100000, -20000)  # Usually negative
            financing_cash_flow = random.uniform(-50000, 100000)  # Can be positive or negative
            
            cash_flow_record = {
                "month": month_year,
                "operating_cash_flow": round(operating_cash_flow, 2),
                "investing_cash_flow": round(investing_cash_flow, 2),
                "financing_cash_flow": round(financing_cash_flow, 2),
                "net_cash_flow": round(operating_cash_flow + investing_cash_flow + financing_cash_flow, 2),
                "free_cash_flow": round(operating_cash_flow + investing_cash_flow, 2)
            }
            cash_flow_data.append(cash_flow_record)
            
            # Progress logging
            if (month + 1) % 6 == 0:
                logger.info(f"Generated {month + 1}/{num_months} months of financial data...")
        
        # Create DataFrames
        df_pnl = pd.DataFrame(pnl_data)
        df_budget = pd.DataFrame(budget_data)
        df_cash_flow = pd.DataFrame(cash_flow_data)
        
        # Add calculated metrics
        df_pnl = self._add_calculated_metrics(df_pnl)
        
        # Generate additional financial reports
        quarterly_summary = self._generate_quarterly_summary(df_pnl)
        financial_ratios = self._generate_financial_ratios(df_pnl, df_cash_flow)
        
        logger.info(f"✅ Successfully generated financial data for {num_months} months")
        
        return {
            "pnl": df_pnl,
            "budget_vs_actual": df_budget,
            "cash_flow": df_cash_flow,
            "quarterly_summary": quarterly_summary,
            "financial_ratios": financial_ratios
        }
    
    def _add_calculated_metrics(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add calculated financial metrics."""
        
        # Revenue growth rate (month over month)
        df['revenue_growth_mom'] = df['total_revenue'].pct_change() * 100
        
        # Year over year growth (if enough data)
        if len(df) >= 12:
            df['revenue_growth_yoy'] = df['total_revenue'].pct_change(periods=12) * 100
        else:
            df['revenue_growth_yoy'] = 0
        
        # Expense ratio
        df['expense_ratio'] = (df['total_expenses'] / df['total_revenue'] * 100).round(1)
        
        # Revenue per employee (assuming 50 employees as base)
        df['revenue_per_employee'] = (df['total_revenue'] / 50).round(2)
        
        # Cash conversion rate
        df['cash_conversion_rate'] = ((df['ebitda'] / df['total_revenue']) * 100).round(1)
        
        return df
    
    def _generate_quarterly_summary(self, df_pnl: pd.DataFrame) -> pd.DataFrame:
        """Generate quarterly financial summary."""
        df_pnl['quarter'] = pd.to_datetime(df_pnl['date']).dt.to_period('Q')
        
        quarterly = df_pnl.groupby('quarter').agg({
            'total_revenue': 'sum',
            'gross_profit': 'sum',
            'total_expenses': 'sum',
            'ebitda': 'sum',
            'net_income': 'sum'
        }).round(2)
        
        # Calculate quarterly metrics
        quarterly['gross_margin'] = ((quarterly['gross_profit'] / quarterly['total_revenue']) * 100).round(1)
        quarterly['ebitda_margin'] = ((quarterly['ebitda'] / quarterly['total_revenue']) * 100).round(1)
        quarterly['net_margin'] = ((quarterly['net_income'] / quarterly['total_revenue']) * 100).round(1)
        quarterly['quarter_growth'] = (quarterly['total_revenue'].pct_change() * 100).round(1)
        
        quarterly.reset_index(inplace=True)
        quarterly['quarter'] = quarterly['quarter'].astype(str)
        
        return quarterly
    
    def _generate_financial_ratios(self, df_pnl: pd.DataFrame, df_cash_flow: pd.DataFrame) -> pd.DataFrame:
        """Generate financial ratios and KPIs."""
        latest_month = df_pnl.iloc[-1]
        
        # Assume balance sheet values
        total_assets = latest_month['total_revenue'] * 2.5  # Revenue multiple
        total_liabilities = total_assets * 0.4
        equity = total_assets - total_liabilities
        
        ratios = {
            "metric": [
                "Current Ratio", "Quick Ratio", "Debt to Equity", "ROE",
                "ROA", "Asset Turnover", "Inventory Turnover", "Receivables Turnover",
                "Gross Margin", "Operating Margin", "Net Margin", "EBITDA Margin"
            ],
            "value": [
                1.5,  # Current Ratio
                1.2,  # Quick Ratio
                round(total_liabilities / equity, 2),  # Debt to Equity
                round((latest_month['net_income'] * 12 / equity) * 100, 1),  # ROE
                round((latest_month['net_income'] * 12 / total_assets) * 100, 1),  # ROA
                round(latest_month['total_revenue'] * 12 / total_assets, 2),  # Asset Turnover
                8.5,  # Inventory Turnover
                6.2,  # Receivables Turnover
                latest_month['gross_margin'],  # Gross Margin
                latest_month['ebitda_margin'],  # Operating Margin
                latest_month['net_margin'],  # Net Margin
                latest_month['ebitda_margin']  # EBITDA Margin
            ],
            "benchmark": [1.5, 1.0, 0.5, 15.0, 8.0, 1.2, 6.0, 8.0, 65.0, 20.0, 15.0, 25.0],
            "status": ["Good", "Good", "Fair", "Good", "Fair", "Good", "Good", "Fair", "Good", "Good", "Fair", "Good"]
        }
        
        return pd.DataFrame(ratios)


def main():
    """Test the AI financial data generator."""
    print("💰 Testing AI Financial Data Generator...")
    
    # Initialize generator
    generator = AIFinancialDataGenerator()
    
    print(f"🖥️  Using device: {generator.device}")
    print(f"🤖 Model: {generator.model_name}")
    
    # Generate test data
    print("\n💰 Generating financial data...")
    financial_data = generator.generate_data(12)  # 12 months
    
    print(f"\n✅ Generated financial datasets:")
    for key, df in financial_data.items():
        print(f"  📊 {key}: {len(df)} records")
    
    # Show sample P&L data
    print(f"\n🔍 Sample P&L data:")
    pnl_cols = ['month', 'total_revenue', 'gross_profit', 'ebitda', 'net_income', 'gross_margin']
    print(financial_data['pnl'][pnl_cols].head(3).to_string())
    
    # Show quarterly summary
    print(f"\n📊 Quarterly Summary:")
    print(financial_data['quarterly_summary'].to_string())
    
    # Save sample data
    for name, df in financial_data.items():
        generator.save_data(df, f"financial_{name}_sample.csv")


if __name__ == "__main__":
    main()
