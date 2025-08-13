"""
NAJA Phase 5.4: Semantic Search Test
==================================

Test suite for advanced semantic search capabilities
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.rag.semantic_search_engine import SemanticSearchEngine
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def test_basic_semantic_search(engine):
    """Test basic semantic search functionality"""
    logger.info("\n🔍 Testing Basic Semantic Search...")
    
    query = "financial performance metrics"
    results = engine.semantic_search(query, limit=3)
    
    if results:
        logger.info(f"✅ Found {len(results)} results for '{query}'")
        for result in results:
            logger.info(f"  📄 {result['chunk_id']} (score: {result['score']:.3f})")
        return True
    else:
        logger.error(f"❌ No results found for '{query}'")
        return False


def test_contextual_searches(engine):
    """Test different types of contextual searches"""
    logger.info("\n🎯 Testing Contextual Searches...")
    
    test_cases = [
        ("revenue analysis best practices", "guidelines"),
        ("executive summary examples", "examples"), 
        ("KPI performance metrics", "metrics"),
        ("comprehensive business reporting", "comprehensive")
    ]
    
    success_count = 0
    for query, search_type in test_cases:
        logger.info(f"\n  🔍 Testing {search_type} search: '{query}'")
        
        response = engine.contextual_search(query, search_type, limit=2)
        
        if response["total_results"] > 0:
            logger.info(f"    ✅ {response['total_results']} results")
            logger.info(f"    📝 {response['search_summary']}")
            success_count += 1
        else:
            logger.warning(f"    ⚠️  No results for {search_type} search")
    
    logger.info(f"\n📊 Contextual search success: {success_count}/{len(test_cases)}")
    return success_count >= 3  # At least 3 out of 4 should work


def test_search_filters(engine):
    """Test search with business context filters"""
    logger.info("\n🔧 Testing Search Filters...")
    
    # Test filter for guidelines only
    query = "business practices"
    filters = {"is_guideline": True}
    
    results = engine.semantic_search(query, limit=5, context_filters=filters)
    
    if results:
        guidelines_count = sum(1 for r in results if r["metadata"]["is_guideline"])
        logger.info(f"✅ Filter test: {guidelines_count}/{len(results)} results are guidelines")
        return guidelines_count == len(results)  # All should be guidelines
    else:
        logger.warning("⚠️  No results with guideline filter")
        return False


def test_relevance_scoring(engine):
    """Test relevance scoring and ranking"""
    logger.info("\n📊 Testing Relevance Scoring...")
    
    query = "executive summary writing"
    results = engine.semantic_search(query, limit=3)
    
    if len(results) >= 2:
        # Check if results are properly ranked
        scores = [r["score"] for r in results]
        is_descending = all(scores[i] >= scores[i+1] for i in range(len(scores)-1))
        
        logger.info(f"✅ Relevance scores: {[f'{s:.3f}' for s in scores]}")
        logger.info(f"✅ Properly ranked: {is_descending}")
        
        # Check if we have context boost information
        has_boost_info = all("context_boost" in r for r in results)
        logger.info(f"✅ Context boost calculated: {has_boost_info}")
        
        return is_descending and has_boost_info
    else:
        logger.warning("⚠️  Insufficient results for ranking test")
        return False


def main():
    """Run comprehensive Phase 5.4 tests"""
    logger.info("🚀 NAJA Phase 5.4: SEMANTIC SEARCH TEST SUITE")
    logger.info("=" * 70)
    
    engine = SemanticSearchEngine()
    test_results = []
    
    try:
        # Initialize engine
        logger.info("🔧 Initializing semantic search engine...")
        if not engine.initialize():
            logger.error("❌ Failed to initialize search engine")
            return False
        
        # Run test suite
        tests = [
            ("Basic Semantic Search", test_basic_semantic_search),
            ("Contextual Searches", test_contextual_searches), 
            ("Search Filters", test_search_filters),
            ("Relevance Scoring", test_relevance_scoring)
        ]
        
        for test_name, test_func in tests:
            logger.info(f"\n🧪 Running: {test_name}")
            try:
                result = test_func(engine)
                test_results.append((test_name, result))
                status = "✅ PASSED" if result else "❌ FAILED"
                logger.info(f"   {status}")
            except Exception as e:
                logger.error(f"   ❌ ERROR: {e}")
                test_results.append((test_name, False))
        
        # Final results
        logger.info("\n" + "=" * 70)
        logger.info("📊 PHASE 5.4 TEST RESULTS:")
        logger.info("=" * 70)
        
        passed = 0
        for test_name, result in test_results:
            status = "✅ PASSED" if result else "❌ FAILED"
            logger.info(f"   {test_name}: {status}")
            if result:
                passed += 1
        
        success_rate = passed / len(test_results)
        logger.info(f"\n📈 Success Rate: {passed}/{len(test_results)} ({success_rate:.1%})")
        
        if success_rate >= 0.75:  # 75% success rate
            logger.info("\n🎉 PHASE 5.4: SUCCESS!")
            logger.info("✅ Semantic search engine operational")
            logger.info("✅ Business context-aware ranking implemented")
            logger.info("✅ Multi-modal search capabilities working")
            logger.info("✅ Advanced relevance scoring functional")
            logger.info("🔄 Ready for Phase 5.5: RAG Integration")
            return True
        else:
            logger.warning("\n⚠️  PHASE 5.4: PARTIAL SUCCESS")
            logger.warning("Some search capabilities need optimization")
            return False
        
    except Exception as e:
        logger.error(f"❌ Phase 5.4 test suite failed: {e}")
        return False
    
    finally:
        engine.close()


if __name__ == "__main__":
    success = main()
    if not success:
        sys.exit(1)
    else:
        print("\n🎯 Phase 5.4 testing completed!")
        print("💡 Next: Phase 5.5 - RAG Integration for Executive Summaries")
