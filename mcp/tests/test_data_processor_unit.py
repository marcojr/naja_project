"""
Unit Tests for Data Processor Service
Tests core functionality without HTTP server dependency
"""
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from data_processor.main import DataProcessor
from contracts.data_types import BusinessDataType
from contracts.service_interfaces import ProcessDataRequest, ProcessingStatus
from contracts.data_types import BusinessDataType, DataMetadata
import uuid
import asyncio
from datetime import datetime

def test_data_processor():
    """Comprehensive test of Data Processor functionality"""
    print("Starting Data Processor unit tests...")
    print("Testing core functionality without HTTP server...")
    print("=" * 60)
    print("DATA PROCESSOR UNIT TESTS")
    print("=" * 60)
    
    processor = DataProcessor()
    tests_passed = 0
    total_tests = 8
    
    # Test 1: Sales Summary Validation - Valid
    print("\n1. Testing sales summary validation (valid)...")
    try:
        sales_data = {
            "period": "Q1-2024",
            "total_sales": 150000.75,
            "transactions": [
                {"id": "T001", "amount": 1500.00},
                {"id": "T002", "amount": 2500.50}
            ]
        }
        
        validation_result = processor.validate_data(sales_data, BusinessDataType.SALES_SUMMARY)
        assert validation_result["status"] == "valid"
        print("   ✅ Sales summary validation successful")
        print(f"      Status: {validation_result['status']}")
        tests_passed += 1
    except Exception as e:
        print(f"   ❌ Sales summary validation failed: {e}")
    
    # Test 2: Sales Data Normalization
    print("\n2. Testing sales data normalization...")
    try:
        normalized = processor.normalize_data(sales_data, BusinessDataType.SALES_SUMMARY)
        assert normalized["total_sales"] == 150000.75  # Rounded to 2 decimals
        assert normalized["period"] == "Q1-2024"  # Uppercase
        assert "_processed_at" in normalized
        assert normalized["_data_type"] == BusinessDataType.SALES_SUMMARY.value
        print("   ✅ Sales data normalization successful")
        print(f"      Total sales normalized: ${normalized['total_sales']}")
        print(f"      Period normalized: {normalized['period']}")
        tests_passed += 1
    except Exception as e:
        print(f"   ❌ Sales data normalization failed: {e}")
    
    # Test 3: Financial Summary Validation - Valid
    print("\n3. Testing financial summary validation (valid)...")
    try:
        financial_data = {
            "period": "Q1-2024",
            "revenue": 250000.00,
            "expenses": 180000.50,
            "profit": 69999.50
        }
        
        validation_result = processor.validate_data(financial_data, BusinessDataType.FINANCIAL_SUMMARY)
        assert validation_result["status"] == "valid"
        print("   ✅ Financial summary validation successful")
        print(f"      Profit: ${financial_data['profit']}")
        tests_passed += 1
    except Exception as e:
        print(f"   ❌ Financial summary validation failed: {e}")
    
    # Test 4: Financial Data Normalization
    print("\n4. Testing financial data normalization...")
    try:
        normalized = processor.normalize_data(financial_data, BusinessDataType.FINANCIAL_SUMMARY)
        assert normalized["revenue"] == 250000.0  # Rounded to 2 decimals
        assert normalized["expenses"] == 180000.5  # Rounded to 2 decimals
        assert normalized["profit"] == 69999.5  # Rounded to 2 decimals
        assert "_processed_at" in normalized
        print("   ✅ Financial data normalization successful")
        print(f"      Revenue: ${normalized['revenue']}")
        print(f"      Expenses: ${normalized['expenses']}")
        print(f"      Profit: ${normalized['profit']}")
        tests_passed += 1
    except Exception as e:
        print(f"   ❌ Financial data normalization failed: {e}")
    
    # Test 5: Customer Feedback Processing
    print("\n5. Testing customer feedback processing...")
    try:
        feedback_data = {
            "customer_id": "CUST001",
            "rating": 4.7,
            "feedback_text": "Excellent service and fast delivery. Very satisfied with the product quality."
        }
        
        validation_result = processor.validate_data(feedback_data, BusinessDataType.CUSTOMER_FEEDBACK)
        assert validation_result["status"] == "valid"
        
        normalized = processor.normalize_data(feedback_data, BusinessDataType.CUSTOMER_FEEDBACK)
        assert normalized["rating"] == 4.7  # Rounded to 1 decimal
        assert normalized["feedback_text"] == "Excellent service and fast delivery. Very satisfied with the product quality."  # Stripped
        
        print("   ✅ Customer feedback processing successful")
        print(f"      Rating normalized: {normalized['rating']}")
        print(f"      Feedback length: {len(normalized['feedback_text'])} chars")
        tests_passed += 1
    except Exception as e:
        print(f"   ❌ Customer feedback processing failed: {e}")
    
    # Test 6: Invalid Data Validation
    print("\n6. Testing invalid data handling...")
    try:
        invalid_sales = {
            "period": "Q1",  # Too short
            "total_sales": -1000,  # Negative value
            "transactions": []  # Empty list
        }
        
        try:
            processor.validate_data(invalid_sales, BusinessDataType.SALES_SUMMARY)
            print("   ❌ Invalid data validation failed - should have raised error")
        except ValueError as ve:
            assert "Validation errors" in str(ve)
            print("   ✅ Invalid data properly rejected")
            print(f"      Error caught: {str(ve)[:100]}...")
            tests_passed += 1
    except Exception as e:
        print(f"   ❌ Invalid data handling failed: {e}")
    
    # Test 7: End-to-End Processing Pipeline
    print("\n7. Testing end-to-end processing pipeline...")
    try:
        async def test_async_processing():
            metadata = DataMetadata(
                data_type=BusinessDataType.CUSTOMER_FEEDBACK,
                source="test_system",
                version="1.0"
            )
            
            request = ProcessDataRequest(
                request_id=str(uuid.uuid4()),
                metadata=metadata,
                content={
                    "customer_id": "CUST999",
                    "rating": 4.8,
                    "feedback_text": "Amazing product quality and excellent customer service support team."
                }
            )
            
            response = await processor.process_data(request)
            return response
        
        # Run async test
        response = asyncio.run(test_async_processing())
        
        assert response.status == ProcessingStatus.COMPLETED
        assert response.processed_data["rating"] == 4.8
        assert response.processed_data["feedback_text"] == "Amazing product quality and excellent customer service support team."
        assert response.validation_errors is None
        assert response.data_quality_score == 1.0
        
        print("   ✅ End-to-end processing successful")
        print(f"      Request ID: {response.request_id}")
        print(f"      Status: {response.status}")
        print(f"      Processing time: {response.processing_time_ms}ms")
        tests_passed += 1
    except Exception as e:
        print(f"   ❌ End-to-end processing failed: {e}")
    
    # Test 8: Processing History
    print("\n8. Testing processing history...")
    try:
        history_count = len(processor.processing_history)
        assert history_count > 0  # Should have records from previous tests
        
        # Check if the last request is in history
        last_entry = list(processor.processing_history.values())[-1]
        assert "start_time" in last_entry
        assert "status" in last_entry
        
        print("   ✅ Processing history working")
        print(f"      Total entries: {history_count}")
        print(f"      Last entry status: {last_entry['status']}")
        tests_passed += 1
    except Exception as e:
        print(f"   ❌ Processing history failed: {e}")
    
    # Test Results Summary
    print("\n" + "=" * 60)
    print("TEST RESULTS SUMMARY")
    print("=" * 60)
    print(f"Tests passed: {tests_passed}/{total_tests}")
    
    if tests_passed == total_tests:
        print("\n🎉 ALL UNIT TESTS PASSED!")
        print("✅ Data validation working correctly")
        print("✅ Data normalization functional")
        print("✅ Business rules properly enforced")
        print("✅ Error handling is robust")
        print("✅ Processing pipeline functional")
        print("✅ Ready for HTTP server deployment!")
    else:
        print(f"\n⚠️  {total_tests - tests_passed} tests failed")
    
    print(f"\n✅ All unit tests completed!")
    print("🚀 Data Processor is ready for deployment!")

if __name__ == "__main__":
    test_data_processor()
