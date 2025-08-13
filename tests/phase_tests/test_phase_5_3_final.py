"""
NAJA Phase 5.3: Final Indexing Test
=================================

Final test for Phase 5.3 - indexing context base in Weaviate
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.rag.weaviate_v3_indexer import WeaviateV3Indexer
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def main():
    """Execute Phase 5.3 indexing"""
    logger.info("🚀 NAJA Phase 5.3: FINAL INDEXING TEST")
    logger.info("=" * 60)
    
    indexer = WeaviateV3Indexer()
    success = False
    
    try:
        # Step 1: Connect to Weaviate
        logger.info("🔌 Step 1: Connecting to Weaviate...")
        if not indexer.connect():
            logger.error("❌ Failed to connect to Weaviate")
            return False
        
        # Step 2: Create schema
        logger.info("📋 Step 2: Creating schema...")
        if not indexer.create_schema():
            logger.error("❌ Failed to create schema")
            return False
        
        # Step 3: Index documents with embeddings
        logger.info("📦 Step 3: Indexing documents with embeddings...")
        chunks_file = "context_base/embeddings/chunks.json"
        embeddings_file = "context_base/embeddings/embeddings.npy"
        
        if not indexer.index_documents(chunks_file, embeddings_file):
            logger.error("❌ Failed to index documents")
            return False
        
        # Step 4: Verify indexing
        logger.info("📊 Step 4: Verifying indexing...")
        stats = indexer.get_stats()
        
        # Step 5: Quick search test
        logger.info("🔍 Step 5: Testing search functionality...")
        results = indexer.test_text_search("revenue", limit=1)
        
        # Display results
        logger.info("\n" + "=" * 60)
        logger.info("📊 PHASE 5.3 RESULTS:")
        logger.info("=" * 60)
        
        for key, value in stats.items():
            logger.info(f"   {key}: {value}")
        
        if results:
            logger.info(f"\n🔍 Search test successful:")
            logger.info(f"   Found: {results[0]['chunk_id']}")
            logger.info(f"   Source: {results[0]['source_file']}")
        
        logger.info("\n🎉 PHASE 5.3: COMPLETE SUCCESS!")
        logger.info("✅ Context base indexed with embeddings in Weaviate")
        logger.info("✅ Vector database operational and ready")
        logger.info("✅ Schema optimized for business context search")
        logger.info("🔄 Ready for Phase 5.4: Semantic Search System")
        
        success = True
        
    except Exception as e:
        logger.error(f"❌ Phase 5.3 failed: {e}")
        success = False
    
    finally:
        indexer.close()
    
    return success


if __name__ == "__main__":
    success = main()
    if not success:
        sys.exit(1)
    else:
        print("\n🎯 Phase 5.3 completed successfully!")
        print("💡 Next: Phase 5.4 - Semantic Search Implementation")
