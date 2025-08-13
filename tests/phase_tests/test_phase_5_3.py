"""
NAJA Phase 5.3: Weaviate Indexing Test
====================================

Test script for indexing context base documents in Weaviate
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.rag.simple_weaviate_indexer import SimpleWeaviateIndexer
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def main():
    """Test Phase 5.3 indexing"""
    logger.info("🚀 NAJA Phase 5.3: Document Indexing Test")
    logger.info("=" * 60)
    
    indexer = SimpleWeaviateIndexer()
    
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
        
        # Step 3: Index documents
        logger.info("📦 Step 3: Indexing documents...")
        chunks_file = "context_base/embeddings/chunks.json"
        embeddings_file = "context_base/embeddings/embeddings.npy"
        
        if not indexer.index_documents(chunks_file, embeddings_file):
            logger.error("❌ Failed to index documents")
            return False
        
        # Step 4: Get statistics
        logger.info("📊 Step 4: Getting collection statistics...")
        stats = indexer.get_stats()
        
        logger.info("\n📊 INDEXING RESULTS:")
        logger.info("=" * 40)
        for key, value in stats.items():
            logger.info(f"   {key}: {value}")
        
        logger.info("\n🎉 Phase 5.3 INDEXING: SUCCESS!")
        logger.info("✅ Context base successfully indexed in Weaviate")
        logger.info("🔍 Ready for semantic search in Phase 5.4")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Indexing error: {e}")
        return False
    
    finally:
        indexer.close()


if __name__ == "__main__":
    success = main()
    if not success:
        sys.exit(1)
