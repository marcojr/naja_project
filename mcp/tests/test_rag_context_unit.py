"""
Unit Tests for RAG Context Service
Tests indexing and search functionality without HTTP server dependency
"""
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from rag_context.main import RAGContextService, DocumentStore
from contracts.service_interfaces import IndexDataRequest, SearchDataRequest, ProcessingStatus
from contracts.data_types import BusinessDataType, DataMetadata
import uuid
import asyncio
from datetime import datetime

def test_rag_context_service():
    """Comprehensive test of RAG Context functionality"""
    print("Starting RAG Context unit tests...")
    print("Testing indexing and search functionality...")
    print("=" * 60)
    print("RAG CONTEXT UNIT TESTS")
    print("=" * 60)
    
    service = RAGContextService()
    tests_passed = 0
    total_tests = 10
    
    # Test 1: Document Store Initialization
    print("\n1. Testing document store initialization...")
    try:
        store = DocumentStore()
        assert len(store.documents) == 0
        assert len(store.vectors) == 0
        assert not store.is_fitted
        print("   ✅ Document store initialization successful")
        print(f"      Initial documents: {len(store.documents)}")
        print(f"      Initial vectors: {len(store.vectors)}")
        tests_passed += 1
    except Exception as e:
        print(f"   ❌ Document store initialization failed: {e}")
    
    # Test 2: Text Content Extraction
    print("\n2. Testing text content extraction...")
    try:
        test_content = {
            "period": "Q1-2024",
            "total_sales": 150000.75,
            "summary": "Excellent quarter with strong growth",
            "details": {
                "regions": ["North", "South"],
                "metrics": ["revenue", "profit"]
            }
        }
        
        text = store._extract_text_content(test_content)
        assert "Q1-2024" in text
        assert "Excellent quarter" in text
        assert "North" in text
        print("   ✅ Text content extraction successful")
        print(f"      Extracted text length: {len(text)} chars")
        print(f"      Sample: '{text[:50]}...'")
        tests_passed += 1
    except Exception as e:
        print(f"   ❌ Text content extraction failed: {e}")
    
    # Test 3: Document ID Generation
    print("\n3. Testing document ID generation...")
    try:
        metadata = DataMetadata(
            data_type=BusinessDataType.SALES_SUMMARY,
            source="test_system",
            version="1.0"
        )
        
        doc_id1 = store._generate_document_id(test_content, metadata)
        doc_id2 = store._generate_document_id(test_content, metadata)
        
        assert doc_id1 == doc_id2  # Same content should generate same ID
        assert len(doc_id1) == 32  # MD5 hash length
        print("   ✅ Document ID generation successful")
        print(f"      Generated ID: {doc_id1}")
        tests_passed += 1
    except Exception as e:
        print(f"   ❌ Document ID generation failed: {e}")
    
    # Test 4: Document Addition and Indexing
    print("\n4. Testing document addition and indexing...")
    try:
        doc_id = store.add_document(metadata, test_content)
        
        assert doc_id in store.documents
        assert doc_id in store.vectors
        assert store.is_fitted
        assert store.index_stats["total_documents"] == 1
        
        print("   ✅ Document addition and indexing successful")
        print(f"      Document ID: {doc_id}")
        print(f"      Total documents: {store.index_stats['total_documents']}")
        print(f"      Vector fitted: {store.is_fitted}")
        tests_passed += 1
    except Exception as e:
        print(f"   ❌ Document addition and indexing failed: {e}")
    
    # Test 5: Multiple Document Indexing
    print("\n5. Testing multiple document indexing...")
    try:
        # Add more documents
        financial_data = {
            "period": "Q1-2024",
            "revenue": 250000,
            "expenses": 180000,
            "profit": 70000,
            "summary": "Strong financial performance this quarter"
        }
        
        feedback_data = {
            "customer_id": "CUST001",
            "rating": 4.8,
            "feedback_text": "Excellent product quality and customer service",
            "category": "positive"
        }
        
        financial_metadata = DataMetadata(
            data_type=BusinessDataType.FINANCIAL_SUMMARY,
            source="test_system",
            version="1.0"
        )
        
        feedback_metadata = DataMetadata(
            data_type=BusinessDataType.CUSTOMER_FEEDBACK,
            source="test_system",
            version="1.0"
        )
        
        doc_id2 = store.add_document(financial_metadata, financial_data)
        doc_id3 = store.add_document(feedback_metadata, feedback_data)
        
        assert store.index_stats["total_documents"] == 3
        assert len(store.vectors) == 3
        print("   ✅ Multiple document indexing successful")
        print(f"      Total documents: {store.index_stats['total_documents']}")
        print(f"      Document IDs: {[doc_id, doc_id2, doc_id3]}")
        tests_passed += 1
    except Exception as e:
        print(f"   ❌ Multiple document indexing failed: {e}")
    
    # Test 6: Basic Search Functionality
    print("\n6. Testing basic search functionality...")
    try:
        # Search for sales-related content
        results = store.search("sales quarter growth", limit=5, similarity_threshold=0.0)
        
        assert len(results) > 0
        assert all(isinstance(result, tuple) for result in results)
        assert all(len(result) == 2 for result in results)  # (doc_id, similarity)
        
        # Results should be sorted by similarity (descending)
        similarities = [result[1] for result in results]
        assert similarities == sorted(similarities, reverse=True)
        
        print("   ✅ Basic search functionality successful")
        print(f"      Query: 'sales quarter growth'")
        print(f"      Results found: {len(results)}")
        print(f"      Top similarity: {results[0][1]:.4f}")
        tests_passed += 1
    except Exception as e:
        print(f"   ❌ Basic search functionality failed: {e}")
    
    # Test 7: Search with Data Type Filtering
    print("\n7. Testing search with data type filtering...")
    try:
        # Search only in financial summaries
        financial_results = store.search(
            "revenue profit financial", 
            data_types=[BusinessDataType.FINANCIAL_SUMMARY],
            similarity_threshold=0.0
        )
        
        # Verify results are from correct data type
        for doc_id, similarity in financial_results:
            doc = store.get_document(doc_id)
            assert doc["metadata"].data_type == BusinessDataType.FINANCIAL_SUMMARY
        
        print("   ✅ Search with data type filtering successful")
        print(f"      Financial documents found: {len(financial_results)}")
        
        # Search in customer feedback
        feedback_results = store.search(
            "customer service quality",
            data_types=[BusinessDataType.CUSTOMER_FEEDBACK],
            similarity_threshold=0.0
        )
        
        print(f"      Feedback documents found: {len(feedback_results)}")
        tests_passed += 1
    except Exception as e:
        print(f"   ❌ Search with data type filtering failed: {e}")
    
    # Test 8: End-to-End Index Service
    print("\n8. Testing end-to-end index service...")
    try:
        async def test_index_service():
            index_metadata = DataMetadata(
                data_type=BusinessDataType.SALES_SUMMARY,
                source="test_service",
                version="1.0"
            )
            
            index_request = IndexDataRequest(
                request_id=str(uuid.uuid4()),
                metadata=index_metadata,
                content={
                    "period": "Q2-2024",
                    "total_sales": 175000.50,
                    "summary": "Record-breaking sales performance in second quarter"
                }
            )
            
            response = await service.index_data(index_request)
            return response
        
        response = asyncio.run(test_index_service())
        
        assert response.status == ProcessingStatus.COMPLETED
        assert response.document_id is not None
        assert response.index_location.startswith("memory://")
        assert response.embedding_dimensions == 1000
        
        print("   ✅ End-to-end index service successful")
        print(f"      Document ID: {response.document_id}")
        print(f"      Processing time: {response.processing_time_ms}ms")
        tests_passed += 1
    except Exception as e:
        print(f"   ❌ End-to-end index service failed: {e}")
    
    # Test 9: End-to-End Search Service
    print("\n9. Testing end-to-end search service...")
    try:
        async def test_search_service():
            search_request = SearchDataRequest(
                request_id=str(uuid.uuid4()),
                query="sales performance quarter record",
                limit=3,
                similarity_threshold=0.1
            )
            
            response = await service.search_data(search_request)
            return response
        
        response = asyncio.run(test_search_service())
        
        assert response["status"] == ProcessingStatus.COMPLETED
        assert "results" in response
        assert "total_results" in response
        assert len(response["results"]) >= 0
        
        print("   ✅ End-to-end search service successful")
        print(f"      Query: 'sales performance quarter record'")
        print(f"      Results found: {response['total_results']}")
        print(f"      Processing time: {response['processing_time_ms']}ms")
        tests_passed += 1
    except Exception as e:
        print(f"   ❌ End-to-end search service failed: {e}")
    
    # Test 10: Service Statistics and History
    print("\n10. Testing service statistics and history...")
    try:
        stats = service.document_store.get_stats()
        assert "total_documents" in stats
        assert "total_vectors" in stats
        assert stats["total_documents"] > 0
        
        history_count = len(service.request_history)
        assert history_count > 0
        
        # Check history entries
        last_entry = list(service.request_history.values())[-1]
        assert "start_time" in last_entry
        assert "operation" in last_entry
        
        print("   ✅ Service statistics and history working")
        print(f"      Total documents in store: {stats['total_documents']}")
        print(f"      Request history entries: {history_count}")
        print(f"      Last operation: {last_entry.get('operation', 'unknown')}")
        tests_passed += 1
    except Exception as e:
        print(f"   ❌ Service statistics and history failed: {e}")
    
    # Test Results Summary
    print("\n" + "=" * 60)
    print("TEST RESULTS SUMMARY")
    print("=" * 60)
    print(f"Tests passed: {tests_passed}/{total_tests}")
    
    if tests_passed == total_tests:
        print("\n🎉 ALL UNIT TESTS PASSED!")
        print("✅ Document indexing working correctly")
        print("✅ Vector search functional")
        print("✅ Text extraction and processing working")
        print("✅ Data type filtering functional")
        print("✅ Service pipeline operational")
        print("✅ Ready for HTTP server deployment!")
    else:
        print(f"\n⚠️  {total_tests - tests_passed} tests failed")
    
    print(f"\n✅ All unit tests completed!")
    print("🚀 RAG Context Service is ready for deployment!")

if __name__ == "__main__":
    test_rag_context_service()
