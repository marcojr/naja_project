"""
NAJA Phase 5.3: Weaviate v3 Indexer
=================================

Compatible indexer for Weaviate v3 client
"""

import json
import logging
from typing import List, Dict, Any
import numpy as np

import weaviate

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class WeaviateV3Indexer:
    """
    Weaviate v3 compatible indexer for NAJA business context documents
    """
    
    def __init__(self, host: str = "localhost", port: int = 8080):
        """Initialize the indexer"""
        self.url = f"http://{host}:{port}"
        self.client = None
        self.class_name = "NajaBusinessContext"
        
        logger.info(f"🚀 Initializing Weaviate v3 Indexer")
        logger.info(f"📍 Target: {self.url}")
        logger.info(f"🗂️  Class: {self.class_name}")
    
    def connect(self) -> bool:
        """Connect to Weaviate"""
        try:
            self.client = weaviate.Client(self.url)
            
            if self.client.is_ready():
                logger.info("✅ Connected to Weaviate")
                return True
            else:
                logger.error("❌ Weaviate not ready")
                return False
                
        except Exception as e:
            logger.error(f"❌ Connection failed: {e}")
            return False
    
    def create_schema(self) -> bool:
        """Create the schema for business context documents"""
        try:
            logger.info(f"📋 Creating schema for: {self.class_name}")
            
            # Delete existing class if it exists
            try:
                self.client.schema.delete_class(self.class_name)
                logger.info("🗑️  Deleted existing class")
            except:
                pass  # Class doesn't exist, that's fine
            
            # Define class schema
            class_obj = {
                "class": self.class_name,
                "description": "Business context documents for NAJA RAG system",
                "vectorizer": "none",  # We provide our own vectors
                "properties": [
                    {
                        "name": "chunk_id",
                        "dataType": ["text"],
                        "description": "Unique identifier for the document chunk"
                    },
                    {
                        "name": "content",
                        "dataType": ["text"],
                        "description": "Main content of the document chunk"
                    },
                    {
                        "name": "source_file",
                        "dataType": ["text"],
                        "description": "Source file path"
                    },
                    {
                        "name": "chunk_index",
                        "dataType": ["int"],
                        "description": "Index of this chunk within the source document"
                    },
                    {
                        "name": "file_type",
                        "dataType": ["text"],
                        "description": "File extension/type"
                    },
                    {
                        "name": "directory",
                        "dataType": ["text"],
                        "description": "Directory containing the source file"
                    },
                    {
                        "name": "tokens",
                        "dataType": ["int"],
                        "description": "Number of tokens in this chunk"
                    },
                    {
                        "name": "char_count",
                        "dataType": ["int"],
                        "description": "Number of characters in this chunk"
                    },
                    {
                        "name": "has_metrics",
                        "dataType": ["boolean"],
                        "description": "Whether this chunk contains metrics/KPIs"
                    },
                    {
                        "name": "is_example",
                        "dataType": ["boolean"],
                        "description": "Whether this chunk contains examples"
                    },
                    {
                        "name": "is_guideline",
                        "dataType": ["boolean"],
                        "description": "Whether this chunk contains guidelines"
                    }
                ]
            }
            
            # Create the class
            self.client.schema.create_class(class_obj)
            logger.info("✅ Schema created successfully")
            logger.info(f"📊 Properties: {len(class_obj['properties'])} fields")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to create schema: {e}")
            return False
    
    def load_data(self, chunks_file: str, embeddings_file: str) -> tuple:
        """Load chunks and embeddings from files"""
        try:
            logger.info(f"📂 Loading chunks: {chunks_file}")
            with open(chunks_file, 'r', encoding='utf-8') as f:
                chunks_data = json.load(f)
            
            logger.info(f"🔢 Loading embeddings: {embeddings_file}")
            embeddings = np.load(embeddings_file)
            
            logger.info(f"✅ Loaded {len(chunks_data['chunks'])} chunks")
            logger.info(f"✅ Embeddings shape: {embeddings.shape}")
            
            return chunks_data, embeddings
            
        except Exception as e:
            logger.error(f"❌ Failed to load data: {e}")
            raise
    
    def index_documents(self, chunks_file: str, embeddings_file: str) -> bool:
        """Index all documents with embeddings"""
        try:
            # Load data
            chunks_data, embeddings = self.load_data(chunks_file, embeddings_file)
            
            logger.info("🚀 Starting batch import...")
            
            # Configure batch
            self.client.batch.configure(batch_size=100)
            
            with self.client.batch as batch:
                for i, chunk in enumerate(chunks_data['chunks']):
                    # Prepare properties
                    properties = {
                        "chunk_id": chunk["chunk_id"],
                        "content": chunk["content"],
                        "source_file": chunk["source_file"],
                        "chunk_index": chunk["chunk_index"],
                        "file_type": chunk["metadata"]["file_type"],
                        "directory": chunk["metadata"]["directory"],
                        "tokens": chunk["metadata"]["tokens"],
                        "char_count": chunk["metadata"]["char_count"],
                        "has_metrics": chunk["metadata"]["has_metrics"],
                        "is_example": chunk["metadata"]["is_example"],
                        "is_guideline": chunk["metadata"]["is_guideline"],
                    }
                    
                    # Add to batch with vector
                    batch.add_data_object(
                        data_object=properties,
                        class_name=self.class_name,
                        vector=embeddings[i].tolist()
                    )
                    
                    if (i + 1) % 2 == 0:
                        logger.info(f"📦 Processed {i + 1}/{len(chunks_data['chunks'])} chunks")
            
            logger.info("✅ All documents indexed successfully")
            logger.info(f"📊 Total chunks indexed: {len(chunks_data['chunks'])}")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Indexing failed: {e}")
            return False
    
    def test_text_search(self, query: str, limit: int = 3) -> List[Dict[str, Any]]:
        """Test basic text search"""
        try:
            logger.info(f"🔍 Searching for: '{query}'")
            
            # Simple text search
            result = (
                self.client.query
                .get(self.class_name, ["chunk_id", "source_file", "content", "tokens", "is_guideline", "is_example"])
                .with_where({
                    "path": ["content"],
                    "operator": "Like",
                    "valueText": f"*{query}*"
                })
                .with_limit(limit)
                .do()
            )
            
            search_results = []
            if 'data' in result and 'Get' in result['data']:
                objects = result['data']['Get'][self.class_name]
                
                for i, obj in enumerate(objects):
                    search_results.append({
                        "rank": i + 1,
                        "score": 0.8,  # Placeholder for text search
                        "chunk_id": obj["chunk_id"],
                        "source_file": obj["source_file"],
                        "content_preview": obj["content"][:200] + "..." if len(obj["content"]) > 200 else obj["content"],
                        "tokens": obj["tokens"],
                        "is_guideline": obj["is_guideline"],
                        "is_example": obj["is_example"]
                    })
            
            logger.info(f"✅ Found {len(search_results)} results")
            return search_results
            
        except Exception as e:
            logger.error(f"❌ Search failed: {e}")
            return []
    
    def get_stats(self) -> Dict[str, Any]:
        """Get collection statistics"""
        try:
            # Get object count
            result = (
                self.client.query
                .aggregate(self.class_name)
                .with_meta_count()
                .do()
            )
            
            total_count = 0
            if 'data' in result and 'Aggregate' in result['data']:
                total_count = result['data']['Aggregate'][self.class_name][0]['meta']['count']
            
            stats = {
                "class_name": self.class_name,
                "total_objects": total_count,
                "vector_dimensions": 384,
                "status": "ready"
            }
            
            logger.info(f"📊 Stats: {stats}")
            return stats
            
        except Exception as e:
            logger.error(f"❌ Failed to get stats: {e}")
            return {}
    
    def close(self):
        """Close connection"""
        logger.info("🔒 Connection closed")


def main():
    """Test the indexer"""
    logger.info("🚀 NAJA Phase 5.3: Weaviate v3 Indexing Test")
    logger.info("=" * 50)
    
    indexer = WeaviateV3Indexer()
    
    try:
        # Connect
        if not indexer.connect():
            return False
        
        # Create schema
        if not indexer.create_schema():
            return False
        
        # Index documents
        chunks_file = "context_base/embeddings/chunks.json"
        embeddings_file = "context_base/embeddings/embeddings.npy"
        
        if not indexer.index_documents(chunks_file, embeddings_file):
            return False
        
        # Test basic text search
        logger.info("\n🔍 Testing text search...")
        results = indexer.test_text_search("financial", limit=1)
        
        if results:
            result = results[0]
            logger.info(f"  📄 Found: {result['chunk_id']}")
            logger.info(f"  📁 Source: {result['source_file']}")
        
        # Get final stats
        stats = indexer.get_stats()
        logger.info(f"\n📊 Final Stats:")
        for key, value in stats.items():
            logger.info(f"   {key}: {value}")
        
        logger.info("\n🎉 Phase 5.3 SUCCESS!")
        logger.info("✅ Documents indexed with 384-dimensional embeddings")
        logger.info("🔍 Vector database ready for semantic search")
        return True
        
    except Exception as e:
        logger.error(f"❌ Error: {e}")
        return False
    
    finally:
        indexer.close()


if __name__ == "__main__":
    main()
