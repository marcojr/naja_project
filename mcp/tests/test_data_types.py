"""
Test Data Types and Business Models
===================================

Tests for data_types.py module to ensure:
- BusinessDataType enum works correctly
- DataMetadata validation functions properly
- Business data models validate input correctly
- Type safety is enforced
"""

import pytest
from datetime import datetime
from pydantic import ValidationError

try:
    from contracts.data_types import (
        BusinessDataType,
        DataMetadata,
        SalesSummaryData,
        FinancialSummaryData
    )
except ImportError:
    # Fallback import for testing
    import sys
    sys.path.append('..')
    from contracts.data_types import (
        BusinessDataType,
        DataMetadata,
        SalesSummaryData,
        FinancialSummaryData
    )


class TestBusinessDataType:
    """Test BusinessDataType enum functionality"""
    
    def test_enum_values(self):
        """Test that all expected enum values exist"""
        expected_types = [
            "sales_summary",
            "financial_summary", 
            "kpi_alerts",
            "quarterly_review",
            "customer_feedback",
            "market_analysis",
            "inventory_report",
            "operational_metrics"
        ]
        
        actual_types = BusinessDataType.get_all_types()
        
        assert len(actual_types) == 8
        for expected_type in expected_types:
            assert expected_type in actual_types
    
    def test_valid_type_checking(self):
        """Test type validation methods"""
        # Valid types
        assert BusinessDataType.is_valid_type("sales_summary") == True
        assert BusinessDataType.is_valid_type("financial_summary") == True
        
        # Invalid types
        assert BusinessDataType.is_valid_type("invalid_type") == False
        assert BusinessDataType.is_valid_type("") == False
        assert BusinessDataType.is_valid_type(None) == False
    
    def test_enum_string_behavior(self):
        """Test that enum behaves like string"""
        data_type = BusinessDataType.SALES_SUMMARY
        
        # Should be usable as string
        assert str(data_type) == "sales_summary"
        assert data_type == "sales_summary"
        
        # Should work in string operations
        assert f"Type: {data_type}" == "Type: sales_summary"


class TestDataMetadata:
    """Test DataMetadata model functionality"""
    
    def test_valid_metadata_creation(self):
        """Test creating valid metadata"""
        metadata = DataMetadata(
            source="test_system",
            data_type=BusinessDataType.SALES_SUMMARY
        )
        
        assert metadata.source == "test_system"
        assert metadata.data_type == BusinessDataType.SALES_SUMMARY
        assert metadata.version == "1.0"  # Default value
        assert isinstance(metadata.timestamp, datetime)
        assert metadata.tags is None  # Default value
        assert metadata.correlation_id is None  # Default value
    
    def test_metadata_with_all_fields(self):
        """Test metadata with all optional fields"""
        test_timestamp = datetime.now()
        
        metadata = DataMetadata(
            source="erp_system",
            timestamp=test_timestamp,
            version="2.0",
            data_type=BusinessDataType.FINANCIAL_SUMMARY,
            tags=["quarterly", "important"],
            correlation_id="batch_001"
        )
        
        assert metadata.source == "erp_system"
        assert metadata.timestamp == test_timestamp
        assert metadata.version == "2.0"
        assert metadata.data_type == BusinessDataType.FINANCIAL_SUMMARY
        assert metadata.tags == ["quarterly", "important"]
        assert metadata.correlation_id == "batch_001"
    
    def test_metadata_validation_errors(self):
        """Test that invalid metadata raises validation errors"""
        
        # Missing required fields
        with pytest.raises(ValidationError):
            DataMetadata()  # Missing source and data_type
        
        # Invalid data type
        with pytest.raises(ValidationError):
            DataMetadata(
                source="test",
                data_type="invalid_type"  # Should be BusinessDataType
            )
    
    def test_metadata_json_serialization(self):
        """Test that metadata can be serialized to/from JSON"""
        metadata = DataMetadata(
            source="test_system",
            data_type=BusinessDataType.SALES_SUMMARY,
            tags=["test", "validation"]
        )
        
        # Serialize to dict (JSON-like)
        data_dict = metadata.model_dump()
        
        assert "source" in data_dict
        assert "data_type" in data_dict
        assert "timestamp" in data_dict
        assert data_dict["data_type"] == "sales_summary"
        
        # Deserialize back
        restored_metadata = DataMetadata(**data_dict)
        assert restored_metadata.source == metadata.source
        assert restored_metadata.data_type == metadata.data_type


class TestSalesSummaryData:
    """Test SalesSummaryData model"""
    
    def test_valid_sales_data(self):
        """Test creating valid sales summary data"""
        sales_data = SalesSummaryData(
            total_sales=15000.50,
            period="2024-Q1",
            top_products=["Product A", "Product B"],
            sales_by_region={"North": 8000.0, "South": 7000.5}
        )
        
        assert sales_data.total_sales == 15000.50
        assert sales_data.period == "2024-Q1"
        assert len(sales_data.top_products) == 2
        assert sales_data.sales_by_region["North"] == 8000.0
    
    def test_sales_data_defaults(self):
        """Test default values for optional fields"""
        sales_data = SalesSummaryData(
            total_sales=10000.0,
            period="2024-Q2"
        )
        
        assert sales_data.top_products == []  # Default empty list
        assert sales_data.sales_by_region == {}  # Default empty dict
    
    def test_sales_data_validation(self):
        """Test validation of sales data"""
        
        # Invalid type for total_sales
        with pytest.raises(ValidationError):
            SalesSummaryData(
                total_sales="not_a_number",  # Should be float
                period="2024-Q1"
            )
        
        # Missing required fields
        with pytest.raises(ValidationError):
            SalesSummaryData(period="2024-Q1")  # Missing total_sales


class TestFinancialSummaryData:
    """Test FinancialSummaryData model"""
    
    def test_valid_financial_data(self):
        """Test creating valid financial summary data"""
        financial_data = FinancialSummaryData(
            revenue=100000.0,
            expenses=75000.0,
            profit_margin=25.0,
            budget_variance=5.5
        )
        
        assert financial_data.revenue == 100000.0
        assert financial_data.expenses == 75000.0
        assert financial_data.profit_margin == 25.0
        assert financial_data.budget_variance == 5.5
    
    def test_financial_data_validation(self):
        """Test validation of financial data"""
        
        # Invalid data types
        with pytest.raises(ValidationError):
            FinancialSummaryData(
                revenue="100k",  # Should be float
                expenses=75000.0,
                profit_margin=25.0,
                budget_variance=5.5
            )


class TestIntegration:
    """Integration tests combining multiple models"""
    
    def test_complete_business_data_workflow(self):
        """Test a complete workflow with metadata and business data"""
        
        # Create metadata
        metadata = DataMetadata(
            source="integration_test",
            data_type=BusinessDataType.SALES_SUMMARY,
            correlation_id="test_workflow_001"
        )
        
        # Create business data
        sales_data = SalesSummaryData(
            total_sales=25000.0,
            period="2024-Q1",
            top_products=["Product X", "Product Y", "Product Z"],
            sales_by_region={
                "North America": 15000.0,
                "Europe": 8000.0,
                "Asia": 2000.0
            }
        )
        
        # Verify they work together
        assert metadata.data_type == BusinessDataType.SALES_SUMMARY
        assert sales_data.total_sales == 25000.0
        
        # Simulate service payload
        service_payload = {
            "metadata": metadata.model_dump(),
            "content": sales_data.model_dump()
        }
        
        # Verify serialization worked
        assert service_payload["metadata"]["data_type"] == "sales_summary"
        assert service_payload["content"]["total_sales"] == 25000.0
        
        # Verify deserialization works
        restored_metadata = DataMetadata(**service_payload["metadata"])
        restored_sales_data = SalesSummaryData(**service_payload["content"])
        
        assert restored_metadata.source == "integration_test"
        assert restored_sales_data.period == "2024-Q1"


if __name__ == "__main__":
    # Run tests if executed directly
    pytest.main([__file__, "-v"])
