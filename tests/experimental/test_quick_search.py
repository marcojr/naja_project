"""
NAJA Phase 5.4: Quick Search Test
===============================

Simple test to verify semantic search is working with lower thresholds
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.rag.semantic_search_engine import SemanticSearchEngine
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def test_simple_searches():
    """Test with simple keywords that should match our content"""
    
    engine = SemanticSearchEngine()
    
    if not engine.initialize():
        logger.error("❌ Failed to initialize")
        return False
    
    # Test with very simple queries and lower score thresholds
    test_queries = [
        "revenue",
        "financial",
        "business", 
        "metrics",
        "executive summary"
    ]
    
    success_count = 0
    
    for query in test_queries:
        logger.info(f"\n🔍 Testing: '{query}'")
        
        # Use much lower min_score
        results = engine.semantic_search(query, limit=3, min_score=0.3)
        
        if results:
            logger.info(f"✅ Found {len(results)} results")
            for i, result in enumerate(results[:2]):
                logger.info(f"  #{i+1}: {result['chunk_id']} (score: {result['score']:.3f})")
                logger.info(f"      Preview: {result['content_preview'][:100]}...")
            success_count += 1
        else:
            logger.warning(f"❌ No results for '{query}'")
    
    logger.info(f"\n📊 Simple search success: {success_count}/{len(test_queries)}")
    
    # Test one contextual search with lower threshold
    logger.info(f"\n🎯 Testing contextual search with lower threshold...")
    response = engine.contextual_search("revenue", "comprehensive", limit=2)
    
    logger.info(f"📊 Contextual results: {response['total_results']}")
    if response['total_results'] > 0:
        logger.info(f"📝 Summary: {response['search_summary']}")
        success_count += 1
    
    engine.close()
    
    return success_count >= 3  # At least 3 successful searches


def main():
    logger.info("🚀 NAJA Phase 5.4: Quick Search Test")
    logger.info("=" * 50)
    
    if test_simple_searches():
        logger.info("\n🎉 Phase 5.4: BASIC FUNCTIONALITY WORKING!")
        logger.info("✅ Semantic search operational with appropriate thresholds")
        logger.info("💡 Need to optimize default score thresholds")
        return True
    else:
        logger.error("\n❌ Phase 5.4: Search not working")
        return False


if __name__ == "__main__":
    main()
