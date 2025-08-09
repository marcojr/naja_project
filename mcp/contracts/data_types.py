"""
MCP Service Contracts - Business Data Types
============================================

This file defines the business data types that flow between MCP services.
Based on training examples, we identified 8 main types:

1. sales_summary - Sales summaries
2. financial_summary - Financial summaries
3. kpi_alerts - KPI alerts
4. quarterly_review - Quarterly reviews
5. customer_feedback - Customer feedback
6. market_analysis - Market analysis
7. inventory_report - Inventory reports
8. operational_metrics - Operational metrics

Why this is important:
- Standardizes communication between services
- Enables runtime type validation
- Facilitates adding new types in the future
- Serves as contract between developers
"""

from enum import Enum
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime


class BusinessDataType(str, Enum):
    """
    Enum that defines business data types supported by the MCP system.
    
    Each type represents a category of business information that can be:
    - Processed by the Data Processor
    - Indexed by the RAG Context
    - Summarized by the LLM Summarizer
    - Evaluated by the Quality Evaluator
    """
    SALES_SUMMARY = "sales_summary"
    FINANCIAL_SUMMARY = "financial_summary"  
    KPI_ALERTS = "kpi_alerts"
    QUARTERLY_REVIEW = "quarterly_review"
    CUSTOMER_FEEDBACK = "customer_feedback"
    MARKET_ANALYSIS = "market_analysis"
    INVENTORY_REPORT = "inventory_report"
    OPERATIONAL_METRICS = "operational_metrics"

    @classmethod
    def get_all_types(cls) -> List[str]:
        """Returns list with all available data types"""
        return [item.value for item in cls]

    @classmethod
    def is_valid_type(cls, data_type: str) -> bool:
        """Checks if a data type is valid"""
        return data_type in cls.get_all_types()


class DataMetadata(BaseModel):
    """
    Common metadata for all business data types.
    
    Required fields for tracking and auditing:
    - source: data origin (system/user)
    - timestamp: when created/modified
    - version: data schema version
    - data_type: business type (according to enum above)
    """
    source: str = Field(..., description="Data source (e.g. 'erp_system', 'manual_input')")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="UTC creation timestamp")
    version: str = Field(default="1.0", description="Data schema version")
    data_type: BusinessDataType = Field(..., description="Business data type")
    tags: Optional[List[str]] = Field(default=None, description="Tags for additional categorization")
    correlation_id: Optional[str] = Field(default=None, description="ID to correlate related data")


# Examples of how each type would be structured
class SalesSummaryData(BaseModel):
    """Specific structure for sales summary data"""
    total_sales: float = Field(..., description="Total sales in period")
    period: str = Field(..., description="Analyzed period (e.g. '2024-Q1')")
    top_products: List[str] = Field(default_factory=list, description="Top selling products")
    sales_by_region: Dict[str, float] = Field(default_factory=dict, description="Sales by region")


class FinancialSummaryData(BaseModel):
    """Specific structure for financial summary data"""
    revenue: float = Field(..., description="Total revenue")
    expenses: float = Field(..., description="Total expenses")
    profit_margin: float = Field(..., description="Profit margin (%)")
    budget_variance: float = Field(..., description="Budget variance (%)")


# This is just a sample - each type would have its specific structure
# The important thing is that all inherit the same metadata pattern
