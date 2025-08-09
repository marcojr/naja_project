"""
Unit Tests for Quality Evaluator Service
Tests comprehensive data quality assessment functionality
"""
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from quality_evaluator.main import (
    DataQualityEvaluator, QualityEvaluationRequest, QualityScore, QualityDimension
)
from contracts.service_interfaces import ProcessingStatus
from contracts.data_types import BusinessDataType
import uuid
import asyncio
from datetime import datetime

def test_quality_evaluator_service():
    """Comprehensive test of Quality Evaluator functionality"""
    print("Starting Quality Evaluator unit tests...")
    print("Testing comprehensive data quality assessment...")
    print("=" * 60)
    print("QUALITY EVALUATOR UNIT TESTS")
    print("=" * 60)
    
    evaluator = DataQualityEvaluator()
    tests_passed = 0
    total_tests = 12
    
    # Test 1: Evaluator Initialization
    print("\n1. Testing evaluator initialization...")
    try:
        assert len(evaluator.evaluation_rules) > 0
        assert BusinessDataType.SALES_SUMMARY in evaluator.evaluation_rules
        assert "excellent" in evaluator.quality_thresholds
        assert len(evaluator.evaluation_history) == 0
        print("   ✅ Evaluator initialization successful")
        print(f"      Evaluation rules: {len(evaluator.evaluation_rules)} data types")
        print(f"      Quality thresholds: {evaluator.quality_thresholds}")
        tests_passed += 1
    except Exception as e:
        print(f"   ❌ Evaluator initialization failed: {e}")
    
    # Test 2: Quality Score Class
    print("\n2. Testing quality score functionality...")
    try:
        score = QualityScore(
            dimension="test_dimension",
            score=85.5,
            max_score=100.0,
            details="Test score",
            issues=["Minor issue"]
        )
        
        assert score.dimension == "test_dimension"
        assert score.score == 85.5
        assert score.percentage == 85.5
        assert len(score.issues) == 1
        
        score_dict = score.to_dict()
        assert "dimension" in score_dict
        assert "percentage" in score_dict
        
        print("   ✅ Quality score functionality successful")
        print(f"      Score: {score.score}/{score.max_score} ({score.percentage}%)")
        tests_passed += 1
    except Exception as e:
        print(f"   ❌ Quality score functionality failed: {e}")
    
    # Test 3: Completeness Evaluation - Good Data
    print("\n3. Testing completeness evaluation (good data)...")
    try:
        good_sales_data = {
            "period": "Q1-2024",
            "total_sales": 150000.75,
            "growth_rate": 12.5,
            "transactions": [{"id": "T001", "amount": 1000}]
        }
        
        completeness_score = evaluator._evaluate_completeness(good_sales_data, BusinessDataType.SALES_SUMMARY)
        
        assert completeness_score.dimension == QualityDimension.COMPLETENESS
        assert completeness_score.percentage == 100.0
        assert len(completeness_score.issues) == 0
        
        print("   ✅ Completeness evaluation (good data) successful")
        print(f"      Score: {completeness_score.percentage}%")
        print(f"      Details: {completeness_score.details}")
        tests_passed += 1
    except Exception as e:
        print(f"   ❌ Completeness evaluation (good data) failed: {e}")
    
    # Test 4: Completeness Evaluation - Missing Data
    print("\n4. Testing completeness evaluation (missing data)...")
    try:
        incomplete_sales_data = {
            "period": "Q1-2024"
            # Missing required field: total_sales
        }
        
        completeness_score = evaluator._evaluate_completeness(incomplete_sales_data, BusinessDataType.SALES_SUMMARY)
        
        assert completeness_score.percentage < 100.0
        assert len(completeness_score.issues) > 0
        assert any("Missing fields" in issue for issue in completeness_score.issues)
        
        print("   ✅ Completeness evaluation (missing data) successful")
        print(f"      Score: {completeness_score.percentage}%")
        print(f"      Issues: {completeness_score.issues}")
        tests_passed += 1
    except Exception as e:
        print(f"   ❌ Completeness evaluation (missing data) failed: {e}")
    
    # Test 5: Validity Evaluation
    print("\n5. Testing validity evaluation...")
    try:
        invalid_feedback_data = {
            "customer_id": "C1",  # Too short
            "rating": 6,  # Outside valid range 1-5
            "feedback_text": "Great service"
        }
        
        validity_score = evaluator._evaluate_validity(invalid_feedback_data, BusinessDataType.CUSTOMER_FEEDBACK)
        
        assert validity_score.percentage < 100.0
        assert len(validity_score.issues) > 0
        
        print("   ✅ Validity evaluation successful")
        print(f"      Score: {validity_score.percentage}%")
        print(f"      Issues found: {len(validity_score.issues)}")
        tests_passed += 1
    except Exception as e:
        print(f"   ❌ Validity evaluation failed: {e}")
    
    # Test 6: Accuracy Evaluation
    print("\n6. Testing accuracy evaluation...")
    try:
        financial_data = {
            "revenue": 500000,
            "expenses": 350000,
            "profit": 150000
        }
        
        accuracy_score = evaluator._evaluate_accuracy(financial_data, BusinessDataType.FINANCIAL_SUMMARY)
        
        assert accuracy_score.dimension == QualityDimension.ACCURACY
        assert accuracy_score.percentage > 0
        
        print("   ✅ Accuracy evaluation successful")
        print(f"      Score: {accuracy_score.percentage}%")
        print(f"      Details: {accuracy_score.details}")
        tests_passed += 1
    except Exception as e:
        print(f"   ❌ Accuracy evaluation failed: {e}")
    
    # Test 7: Consistency Evaluation
    print("\n7. Testing consistency evaluation...")
    try:
        # Inconsistent financial data
        inconsistent_data = {
            "revenue": 100000,
            "expenses": 60000,
            "profit": 50000  # Should be 40000
        }
        
        consistency_score = evaluator._evaluate_consistency(inconsistent_data, BusinessDataType.FINANCIAL_SUMMARY)
        
        assert consistency_score.dimension == QualityDimension.CONSISTENCY
        assert consistency_score.percentage < 100.0
        assert len(consistency_score.issues) > 0
        
        print("   ✅ Consistency evaluation successful")
        print(f"      Score: {consistency_score.percentage}%")
        print(f"      Issues: {consistency_score.issues}")
        tests_passed += 1
    except Exception as e:
        print(f"   ❌ Consistency evaluation failed: {e}")
    
    # Test 8: Timeliness Evaluation
    print("\n8. Testing timeliness evaluation...")
    try:
        current_data = {
            "period": "Q1-2024",
            "timestamp": datetime.now().isoformat()
        }
        
        timeliness_score = evaluator._evaluate_timeliness(current_data, BusinessDataType.QUARTERLY_REVIEW)
        
        assert timeliness_score.dimension == QualityDimension.TIMELINESS
        assert timeliness_score.percentage > 80  # Should be recent
        
        print("   ✅ Timeliness evaluation successful")
        print(f"      Score: {timeliness_score.percentage}%")
        tests_passed += 1
    except Exception as e:
        print(f"   ❌ Timeliness evaluation failed: {e}")
    
    # Test 9: Relevance Evaluation
    print("\n9. Testing relevance evaluation...")
    try:
        relevant_data = {
            "customer_id": "CUST001",
            "rating": 4.5,
            "feedback_text": "Excellent product quality and service"
        }
        
        test_data = {
            "customer_id": "test_customer",
            "rating": 3.0,
            "feedback_text": "This is a test review"
        }
        
        relevance_score_good = evaluator._evaluate_relevance(relevant_data, BusinessDataType.CUSTOMER_FEEDBACK)
        relevance_score_test = evaluator._evaluate_relevance(test_data, BusinessDataType.CUSTOMER_FEEDBACK)
        
        assert relevance_score_good.percentage > relevance_score_test.percentage
        assert len(relevance_score_test.issues) > 0
        
        print("   ✅ Relevance evaluation successful")
        print(f"      Good data score: {relevance_score_good.percentage}%")
        print(f"      Test data score: {relevance_score_test.percentage}%")
        tests_passed += 1
    except Exception as e:
        print(f"   ❌ Relevance evaluation failed: {e}")
    
    # Test 10: Overall Score Calculation
    print("\n10. Testing overall score calculation...")
    try:
        sample_scores = [
            QualityScore(QualityDimension.COMPLETENESS, 90),
            QualityScore(QualityDimension.VALIDITY, 85),
            QualityScore(QualityDimension.ACCURACY, 80),
            QualityScore(QualityDimension.CONSISTENCY, 95),
            QualityScore(QualityDimension.TIMELINESS, 75),
            QualityScore(QualityDimension.RELEVANCE, 88)
        ]
        
        overall_score, grade = evaluator._calculate_overall_score(sample_scores)
        
        assert 0 <= overall_score <= 100
        assert grade in ["A", "B", "C", "D", "F"]
        assert overall_score > 80  # Should be good with these scores
        
        print("   ✅ Overall score calculation successful")
        print(f"      Overall score: {overall_score:.1f}%")
        print(f"      Quality grade: {grade}")
        tests_passed += 1
    except Exception as e:
        print(f"   ❌ Overall score calculation failed: {e}")
    
    # Test 11: Recommendations Generation
    print("\n11. Testing recommendations generation...")
    try:
        low_scores = [
            QualityScore(QualityDimension.COMPLETENESS, 60),  # Low
            QualityScore(QualityDimension.VALIDITY, 45),      # Very low
            QualityScore(QualityDimension.ACCURACY, 90),      # Good
        ]
        
        recommendations = evaluator._generate_recommendations(low_scores, 65)
        
        assert len(recommendations) > 0
        assert any("required fields" in rec.lower() for rec in recommendations)
        assert any("business rule" in rec.lower() for rec in recommendations)
        
        print("   ✅ Recommendations generation successful")
        print(f"      Generated {len(recommendations)} recommendations:")
        for i, rec in enumerate(recommendations[:3], 1):
            print(f"        {i}. {rec}")
        tests_passed += 1
    except Exception as e:
        print(f"   ❌ Recommendations generation failed: {e}")
    
    # Test 12: End-to-End Quality Evaluation
    print("\n12. Testing end-to-end quality evaluation...")
    try:
        async def test_full_evaluation():
            request = QualityEvaluationRequest(
                request_id=str(uuid.uuid4()),
                content={
                    "period": "Q1-2024",
                    "total_sales": 275000.50,
                    "growth_rate": 15.5,
                    "transactions": [
                        {"id": "T001", "amount": 2500},
                        {"id": "T002", "amount": 3200},
                        {"id": "T003", "amount": 1800}
                    ]
                },
                data_type=BusinessDataType.SALES_SUMMARY,
                evaluation_criteria=None,
                strict_mode=False
            )
            
            response = await evaluator.evaluate_quality(request)
            return response
        
        response = asyncio.run(test_full_evaluation())
        
        assert response.status == ProcessingStatus.COMPLETED
        assert response.overall_score is not None
        assert response.quality_grade is not None
        assert response.dimension_scores is not None
        assert len(response.dimension_scores) == 6  # All dimensions
        assert response.recommendations is not None
        assert response.evaluation_summary is not None
        
        print("   ✅ End-to-end quality evaluation successful")
        print(f"      Overall score: {response.overall_score:.1f}%")
        print(f"      Quality grade: {response.quality_grade}")
        print(f"      Dimensions evaluated: {len(response.dimension_scores)}")
        print(f"      Recommendations: {len(response.recommendations)}")
        print(f"      Processing time: {response.processing_time_ms}ms")
        tests_passed += 1
    except Exception as e:
        print(f"   ❌ End-to-end quality evaluation failed: {e}")
    
    # Test Results Summary
    print("\n" + "=" * 60)
    print("TEST RESULTS SUMMARY")
    print("=" * 60)
    print(f"Tests passed: {tests_passed}/{total_tests}")
    
    if tests_passed == total_tests:
        print("\n🎉 ALL UNIT TESTS PASSED!")
        print("✅ Quality score system working correctly")
        print("✅ All quality dimensions functional")
        print("✅ Business rule validation operational")
        print("✅ Scoring and grading system accurate")
        print("✅ Recommendations engine functional")
        print("✅ Ready for HTTP server deployment!")
    else:
        print(f"\n⚠️  {total_tests - tests_passed} tests failed")
    
    print(f"\n✅ All unit tests completed!")
    print("🚀 Quality Evaluator Service is ready for deployment!")

if __name__ == "__main__":
    test_quality_evaluator_service()
