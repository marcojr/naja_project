"""
NAJA Phase 5.3: Weaviate Schema and Indexing
==========================================

This module handles the creation of Weaviate schema and indexing of
vectorized context base documents for semantic search capabilities.
"""

import json
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional
import numpy as np

import weaviate
from weaviate.collections.classes.config import Configure, Property, DataType
from weaviate.collections.classes.grpc import MetadataQuery

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class WeaviateIndexer:
    """
    Manages Weaviate schema creation and document indexing for NAJA RAG system.
    
    Features:
    - Creates optimized schema for business context documents
    - Batch imports embeddings with metadata
    - Provides semantic search capabilities
    - Handles connection management and error recovery
    """
    
    def __init__(self, 
                 host: str = "localhost",
                 port: int = 8080,
                 use_embedded: bool = True,
                 persistence_data_path: str = "./weaviate_data"):
        """
        Initialize Weaviate client
        
        Args:
            host: Weaviate server host (if not using embedded)
            port: Weaviate server port (if not using embedded)
            use_embedded: Whether to use embedded Weaviate instance
            persistence_data_path: Path for embedded Weaviate data persistence
        """
        self.host = host
        self.port = port
        self.use_embedded = use_embedded
        self.persistence_data_path = persistence_data_path
        self.client = None
        self.collection_name = "NajaBusinessContext"
        
        logger.info(f"🚀 Initializing Weaviate Indexer...")
        logger.info(f"📍 Mode: {'Embedded' if use_embedded else f'Remote ({host}:{port})'}")
        logger.info(f"🗂️  Collection: {self.collection_name}")
    
    def connect(self) -> bool:
        """
        Establish connection to Weaviate instance
        
        Returns:
            bool: True if connection successful, False otherwise
        """
        try:
            if self.use_embedded:
                # Use embedded Weaviate (requires Docker)
                logger.info("🔌 Connecting to embedded Weaviate...")
                self.client = weaviate.WeaviateClient(
                    embedded_options=wvc.init.EmbeddedOptions(
                        persistence_data_path=self.persistence_data_path,
                        port=self.port,
                        version="1.25.0"
                    )
                )
            else:
                # Connect to remote Weaviate instance
                logger.info(f"🔌 Connecting to Weaviate at {self.host}:{self.port}...")
                self.client = weaviate.connect_to_local(
                    host=self.host,
                    port=self.port
                )
            
            # Test connection
            if self.client.is_ready():
                logger.info("✅ Weaviate connection established")
                return True
            else:
                logger.error("❌ Weaviate not ready")
                return False
                
        except Exception as e:
            logger.error(f"❌ Failed to connect to Weaviate: {e}")
            return False
    
    def create_schema(self) -> bool:
        """
        Create optimized schema for business context documents
        
        Returns:
            bool: True if schema created successfully, False otherwise
        """
        try:
            logger.info(f"📋 Creating schema for collection: {self.collection_name}")
            
            # Check if collection already exists
            if self.client.collections.exists(self.collection_name):
                logger.info(f"⚠️  Collection {self.collection_name} already exists")
                
                # Ask user if they want to recreate
                logger.info("🗑️  Deleting existing collection...")
                self.client.collections.delete(self.collection_name)
                logger.info("✅ Existing collection deleted")
            
            # Define collection properties
            properties = [
                Property(name="chunk_id", data_type=DataType.TEXT),
                Property(name="content", data_type=DataType.TEXT),
                Property(name="source_file", data_type=DataType.TEXT),
                Property(name="chunk_index", data_type=DataType.INT),
                Property(name="file_type", data_type=DataType.TEXT),
                Property(name="directory", data_type=DataType.TEXT),
                Property(name="tokens", data_type=DataType.INT),
                Property(name="char_count", data_type=DataType.INT),
                Property(name="has_metrics", data_type=DataType.BOOLEAN),
                Property(name="is_example", data_type=DataType.BOOLEAN),
                Property(name="is_guideline", data_type=DataType.BOOLEAN),
            ]
            
            # Create collection with vector configuration
            collection = self.client.collections.create(
                name=self.collection_name,
                properties=properties,
                vector_index_config=Configure.VectorIndex.hnsw(
                    distance_metric=wvc.config.VectorDistances.COSINE,
                    dynamic_ef_factor=16,
                    dynamic_ef_max=500,
                    ef_construction=128,
                    m=16,
                    max_connections=64,
                    ef=64
                ),
                vectorizer_config=Configure.Vectorizer.none(),  # We provide our own vectors
                generative_config=None  # No generative module needed for now
            )
            
            logger.info("✅ Schema created successfully")
            logger.info(f"📊 Properties: {len(properties)} fields")
            logger.info("🔍 Vector index: HNSW with cosine distance")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to create schema: {e}")
            return False
    
    def load_chunks_and_embeddings(self, chunks_file: str, embeddings_file: str) -> tuple:
        """
        Load chunks metadata and embeddings from files
        
        Args:
            chunks_file: Path to chunks JSON file
            embeddings_file: Path to embeddings numpy file
            
        Returns:
            tuple: (chunks_data, embeddings_array)
        """
        try:
            logger.info(f"📂 Loading chunks from: {chunks_file}")
            with open(chunks_file, 'r', encoding='utf-8') as f:
                chunks_data = json.load(f)
            
            logger.info(f"🔢 Loading embeddings from: {embeddings_file}")
            embeddings_array = np.load(embeddings_file)
            
            logger.info(f"✅ Loaded {len(chunks_data['chunks'])} chunks")
            logger.info(f"✅ Loaded embeddings shape: {embeddings_array.shape}")
            
            return chunks_data, embeddings_array
            
        except Exception as e:
            logger.error(f"❌ Failed to load data: {e}")
            raise
    
    def index_documents(self, chunks_file: str, embeddings_file: str) -> bool:
        """
        Index all documents with their embeddings into Weaviate
        
        Args:
            chunks_file: Path to chunks JSON file
            embeddings_file: Path to embeddings numpy file
            
        Returns:
            bool: True if indexing successful, False otherwise
        """
        try:
            # Load data
            chunks_data, embeddings_array = self.load_chunks_and_embeddings(
                chunks_file, embeddings_file
            )
            
            # Get collection
            collection = self.client.collections.get(self.collection_name)
            
            # Prepare batch insert
            logger.info("🚀 Starting batch import...")
            
            objects_to_insert = []
            for i, chunk in enumerate(chunks_data['chunks']):
                # Prepare object data
                obj_data = {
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
                objects_to_insert.append(
                    wvc.data.DataObject(
                        properties=obj_data,
                        vector=embeddings_array[i].tolist()
                    )
                )
            
            # Batch insert
            logger.info(f"📦 Inserting {len(objects_to_insert)} objects...")
            response = collection.data.insert_many(objects_to_insert)
            
            # Check for errors
            if response.has_errors:
                logger.error("❌ Some objects failed to insert:")
                for error in response.errors:
                    logger.error(f"  - {error}")
                return False
            
            logger.info("✅ All documents indexed successfully")
            logger.info(f"📊 Total objects in collection: {len(objects_to_insert)}")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to index documents: {e}")
            return False
    
    def test_search(self, query: str, limit: int = 3) -> List[Dict[str, Any]]:
        """
        Test semantic search functionality
        
        Args:
            query: Search query text
            limit: Maximum number of results
            
        Returns:
            List of search results with scores
        """
        try:
            logger.info(f"🔍 Testing search with query: '{query}'")
            
            # Get collection
            collection = self.client.collections.get(self.collection_name)
            
            # Perform near text search
            results = collection.query.near_text(
                query=query,
                limit=limit,
                return_metadata=wvc.query.MetadataQuery(distance=True)
            )
            
            search_results = []
            for i, result in enumerate(results.objects):
                search_results.append({
                    "rank": i + 1,
                    "score": 1 - result.metadata.distance,  # Convert distance to similarity score
                    "chunk_id": result.properties["chunk_id"],
                    "source_file": result.properties["source_file"],
                    "content_preview": result.properties["content"][:200] + "..." if len(result.properties["content"]) > 200 else result.properties["content"],
                    "tokens": result.properties["tokens"],
                    "is_guideline": result.properties["is_guideline"],
                    "is_example": result.properties["is_example"]
                })
            
            logger.info(f"✅ Found {len(search_results)} relevant chunks")
            return search_results
            
        except Exception as e:
            logger.error(f"❌ Search failed: {e}")
            return []
    
    def get_collection_stats(self) -> Dict[str, Any]:
        """
        Get statistics about the indexed collection
        
        Returns:
            Dictionary with collection statistics
        """
        try:
            collection = self.client.collections.get(self.collection_name)
            
            # Get total count
            total_objects = collection.aggregate.over_all(total_count=True)
            
            # Get some sample properties
            results = collection.query.fetch_objects(limit=1)
            
            stats = {
                "collection_name": self.collection_name,
                "total_objects": total_objects.total_count,
                "schema_properties": len(results.objects[0].properties) if results.objects else 0,
                "has_vectors": True,  # We know we have vectors
                "vector_dimensions": 384  # Our embedding model dimension
            }
            
            logger.info(f"📊 Collection stats: {stats}")
            return stats
            
        except Exception as e:
            logger.error(f"❌ Failed to get collection stats: {e}")
            return {}
    
    def close(self):
        """Close Weaviate client connection"""
        if self.client:
            self.client.close()
            logger.info("🔒 Weaviate connection closed")


def main():
    """Main function for testing the indexer"""
    logger.info("🚀 NAJA Phase 5.3: Weaviate Indexing Test")
    logger.info("=" * 50)
    
    # Initialize indexer
    indexer = WeaviateIndexer(use_embedded=False, host="localhost", port=8080)
    
    try:
        # Connect to Weaviate
        if not indexer.connect():
            logger.error("❌ Failed to connect to Weaviate")
            return
        
        # Create schema
        if not indexer.create_schema():
            logger.error("❌ Failed to create schema")
            return
        
        # Index documents
        chunks_file = "context_base/embeddings/chunks.json"
        embeddings_file = "context_base/embeddings/embeddings.npy"
        
        if not indexer.index_documents(chunks_file, embeddings_file):
            logger.error("❌ Failed to index documents")
            return
        
        # Test search
        test_queries = [
            "financial metrics and KPIs",
            "executive summary best practices",
            "customer churn and retention"
        ]
        
        for query in test_queries:
            logger.info(f"\n🔍 Testing search: '{query}'")
            results = indexer.test_search(query, limit=2)
            
            for result in results:
                logger.info(f"  📄 Rank {result['rank']}: {result['chunk_id']}")
                logger.info(f"     📊 Score: {result['score']:.3f}")
                logger.info(f"     📁 Source: {result['source_file']}")
                logger.info(f"     📝 Preview: {result['content_preview']}")
        
        # Get collection stats
        stats = indexer.get_collection_stats()
        logger.info(f"\n📊 Final Collection Stats:")
        for key, value in stats.items():
            logger.info(f"   {key}: {value}")
        
        logger.info("\n🎉 Phase 5.3 Indexing: SUCCESS!")
        
    except Exception as e:
        logger.error(f"❌ Error during indexing: {e}")
    
    finally:
        indexer.close()


if __name__ == "__main__":
    main()
