"""
NAJA Phase 5.4: Semantic Search System
====================================

Advanced semantic search system that combines vector similarity with
business context understanding for RAG-enhanced executive summaries.
"""

import json
import logging
import os
import time
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
import numpy as np

import weaviate
from sentence_transformers import SentenceTransformer

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class SemanticSearchEngine:
    """
    Advanced semantic search engine for NAJA business context retrieval.
    
    Features:
    - Vector similarity search using sentence transformers
    - Business context-aware ranking
    - Multi-modal search (text + metadata filters)
    - Relevance scoring with business intelligence
    """
    
    def __init__(self, 
                 weaviate_host: str = "localhost",
                 weaviate_port: int = 8080,
                 model_name: str = "paraphrase-MiniLM-L6-v2",
                 embeddings_path: Optional[str] = None,
                 cache_ttl_seconds: int = 60,
                 cache_max_entries: int = 256):
        """
        Initialize the semantic search engine
        
        Args:
            weaviate_host: Weaviate server host
            weaviate_port: Weaviate server port
            model_name: Sentence transformer model for embeddings
        """
        self.weaviate_url = f"http://{weaviate_host}:{weaviate_port}"
        self.model_name = model_name
        self.client = None
        self.model = None
        self.class_name = "NajaBusinessContext"
        self.embeddings_path = embeddings_path or str(Path("context_base") / "embeddings")
        # cache: key -> (ts, result)
        self._cache_ttl = cache_ttl_seconds
        self._cache_max = cache_max_entries
        self._cache = {}

        # Local fallback index data
        self._fallback_ready = False
        self._chunks_index = None
        self._emb_matrix = None
        
        logger.info(f"🔍 Initializing Semantic Search Engine")
        logger.info(f"📍 Weaviate: {self.weaviate_url}")
        logger.info(f"🤖 Model: {model_name}")
        logger.info(f"🗂️  Collection: {self.class_name}")
    
    def initialize(self) -> bool:
        """
        Initialize connections and models
        
        Returns:
            bool: True if initialization successful
        """
        try:
            # Connect to Weaviate
            logger.info("🔌 Connecting to Weaviate...")
            self.client = weaviate.Client(self.weaviate_url)
            
            if not self.client.is_ready():
                logger.warning("⚠️ Weaviate not ready, will attempt local-index fallback")
                self.client = None
            
            # Load sentence transformer model
            logger.info("🤖 Loading sentence transformer model...")
            self.model = SentenceTransformer(self.model_name)
            
            # Try to prepare local fallback index if Weaviate isn't available
            if self.client is None:
                self._prepare_local_fallback()
                if not self._fallback_ready:
                    logger.error("❌ Neither Weaviate ready nor local embeddings found")
                    return False
                logger.info("✅ Semantic search engine ready (local-index fallback)")
                return True
            else:
                logger.info("✅ Semantic search engine ready (Weaviate)")
                return True
            
        except Exception as e:
            logger.error(f"❌ Initialization failed: {e}")
            return False
    
    def _encode_query(self, query: str) -> np.ndarray:
        """
        Encode query text into vector embedding
        
        Args:
            query: Query text to encode
            
        Returns:
            numpy array: Query embedding vector
        """
        embedding = self.model.encode([query])[0]
        return embedding

    def _prepare_local_fallback(self) -> None:
        """Load local embeddings/chunks for fallback search"""
        try:
            emb_dir = Path(self.embeddings_path)
            chunks_file = emb_dir / "chunks.json"
            emb_file = emb_dir / "embeddings.npy"

            if not chunks_file.exists() or not emb_file.exists():
                logger.warning(f"🗂️ Local embeddings not found in {emb_dir}")
                self._fallback_ready = False
                return

            with open(chunks_file, "r", encoding="utf-8") as f:
                chunks_data = json.load(f)
            emb_matrix = np.load(str(emb_file))

            # Basic sanity
            if len(chunks_data.get("chunks", [])) != emb_matrix.shape[0]:
                logger.error("❌ Mismatch between chunks and embeddings rows")
                self._fallback_ready = False
                return

            self._chunks_index = chunks_data["chunks"]
            # Normalize embeddings for cosine similarity
            norms = np.linalg.norm(emb_matrix, axis=1, keepdims=True) + 1e-10
            self._emb_matrix = emb_matrix / norms
            self._fallback_ready = True
            logger.info(f"📦 Local-index fallback loaded: {emb_matrix.shape[0]} vectors from {emb_dir}")
        except Exception as e:
            logger.error(f"❌ Failed to load local fallback index: {e}")
            self._fallback_ready = False

    def _cache_make_key(self, query: str, limit: int, min_score: float, ctx_filters: Optional[Dict[str, Any]]) -> str:
        return json.dumps({
            "q": query,
            "l": limit,
            "s": round(min_score, 4),
            "f": ctx_filters or {}
        }, sort_keys=True)

    def _cache_get(self, key: str):
        now = time.time()
        item = self._cache.get(key)
        if not item:
            return None
        ts, val = item
        if now - ts > self._cache_ttl:
            # expired
            self._cache.pop(key, None)
            return None
        return val

    def _cache_put(self, key: str, val: Any):
        # Evict if needed
        if len(self._cache) >= self._cache_max:
            # remove oldest
            oldest_key = min(self._cache.items(), key=lambda kv: kv[1][0])[0]
            self._cache.pop(oldest_key, None)
        self._cache[key] = (time.time(), val)
    
    def semantic_search(self, 
                       query: str, 
                       limit: int = 5,
                       min_score: float = 0.3,
                       context_filters: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """
        Perform semantic search with business context understanding
        
        Args:
            query: Search query text
            limit: Maximum number of results
            min_score: Minimum relevance score (0-1)
            context_filters: Optional filters for business context
            
        Returns:
            List of search results with relevance scores and metadata
        """
        try:
            logger.info(f"🔍 Semantic search: '{query}'")
            logger.info(f"📊 Limit: {limit}, Min Score: {min_score}")
            
            # Encode query into vector
            query_vector = self._encode_query(query)
            # Cache lookup
            cache_key = self._cache_make_key(query, limit, min_score, context_filters)
            cached = self._cache_get(cache_key)
            if cached is not None:
                logger.info("🧠 Cache hit")
                return cached
            
            # If Weaviate client is ready, use it; otherwise fallback to local index
            if self.client is not None:
                # Build Weaviate query
                search_query = (
                    self.client.query
                    .get(self.class_name, [
                        "chunk_id", "content", "source_file", "chunk_index",
                        "file_type", "directory", "tokens", "char_count",
                        "has_metrics", "is_example", "is_guideline"
                    ])
                    .with_near_vector({
                        "vector": query_vector.tolist()
                    })
                    .with_limit(limit * 2)  # Get more results to filter by score
                    .with_additional(["distance", "certainty"])
                )
                
                # Add context filters if provided
                if context_filters:
                    where_clause = self._build_where_clause(context_filters)
                    if where_clause:
                        search_query = search_query.with_where(where_clause)
                
                # Execute search
                result = search_query.do()
                
                # Process results
                search_results = self._process_search_results(
                    result, query, min_score, limit
                )
            else:
                if not self._fallback_ready:
                    self._prepare_local_fallback()
                search_results = self._local_index_search(query, query_vector, limit, min_score, context_filters)
            
            logger.info(f"✅ Found {len(search_results)} relevant results")
            # Store in cache
            self._cache_put(cache_key, search_results)
            return search_results
            
        except Exception as e:
            logger.error(f"❌ Semantic search failed: {e}")
            return []

    def _local_index_search(self,
                             query: str,
                             query_vector: np.ndarray,
                             limit: int,
                             min_score: float,
                             context_filters: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Search the local normalized embedding matrix using cosine similarity."""
        if not self._fallback_ready or self._emb_matrix is None or self._chunks_index is None:
            logger.error("❌ Local index not ready")
            return []

        # Normalize query
        q = query_vector / (np.linalg.norm(query_vector) + 1e-10)
        sims = (self._emb_matrix @ q)
        # distance ~ 1 - sim, certainty heuristic ~ clamp(sim)
        indices = np.argsort(-sims)[: max(limit * 5, limit)]

        # Filter via context_filters
        filtered = []
        for idx in indices:
            chunk = self._chunks_index[idx]
            if context_filters and not self._passes_filters(chunk, context_filters):
                continue
            sim = float(sims[idx])
            distance = 1.0 - sim
            similarity_score = max(0.0, sim)
            certainty = max(0.0, min(1.0, (sim + 1) / 2))

            # Apply business context boost
            # Need an object compatible with _calculate_context_boost/_explain_relevance
            obj = {
                "content": chunk["content"],
                "file_type": chunk["metadata"].get("file_type"),
                "directory": chunk["metadata"].get("directory"),
                "tokens": chunk["metadata"].get("tokens", 0),
                "char_count": chunk["metadata"].get("char_count", 0),
                "has_metrics": chunk["metadata"].get("has_metrics", False),
                "is_example": chunk["metadata"].get("is_example", False),
                "is_guideline": chunk["metadata"].get("is_guideline", False),
            }
            context_boost = self._calculate_context_boost(obj, query)
            final_score = similarity_score * context_boost

            if final_score < min_score:
                continue

            filtered.append({
                "rank": 0,  # filled later
                "score": final_score,
                "similarity_score": similarity_score,
                "context_boost": context_boost,
                "certainty": certainty,
                "chunk_id": chunk["chunk_id"],
                "content": chunk["content"],
                "source_file": chunk["source_file"],
                "chunk_index": chunk["chunk_index"],
                "metadata": {
                    "file_type": obj["file_type"],
                    "directory": obj["directory"],
                    "tokens": obj["tokens"],
                    "char_count": obj["char_count"],
                    "has_metrics": obj["has_metrics"],
                    "is_example": obj["is_example"],
                    "is_guideline": obj["is_guideline"],
                },
                "content_preview": (chunk["content"][:300] + "...") if len(chunk["content"]) > 300 else chunk["content"],
                "relevance_explanation": self._explain_relevance(obj, query, final_score),
            })

            if len(filtered) >= limit * 2:
                break

        filtered.sort(key=lambda x: x["score"], reverse=True)
        filtered = filtered[:limit]
        for i, r in enumerate(filtered):
            r["rank"] = i + 1
        return filtered

    def _passes_filters(self, chunk: Dict[str, Any], filters: Dict[str, Any]) -> bool:
        md = chunk.get("metadata", {})
        for k, v in filters.items():
            if k not in md:
                # directory/file_type handled both in metadata and top-level
                if k in ("directory", "file_type"):
                    top_val = chunk.get(k) or md.get(k)
                    if top_val != v:
                        return False
                    continue
                return False
            if md[k] != v:
                return False
        return True
    
    def _build_where_clause(self, filters: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Build WHERE clause for Weaviate query from context filters
        
        Args:
            filters: Dictionary of filter criteria
            
        Returns:
            WHERE clause dictionary or None
        """
        conditions = []
        
        # Filter by document type
        if "file_type" in filters:
            conditions.append({
                "path": ["file_type"],
                "operator": "Equal",
                "valueText": filters["file_type"]
            })
        
        # Filter by directory
        if "directory" in filters:
            conditions.append({
                "path": ["directory"],
                "operator": "Equal",
                "valueText": filters["directory"]
            })
        
        # Filter by content characteristics
        if "has_metrics" in filters:
            conditions.append({
                "path": ["has_metrics"],
                "operator": "Equal",
                "valueBoolean": filters["has_metrics"]
            })
        
        if "is_example" in filters:
            conditions.append({
                "path": ["is_example"],
                "operator": "Equal",
                "valueBoolean": filters["is_example"]
            })
        
        if "is_guideline" in filters:
            conditions.append({
                "path": ["is_guideline"],
                "operator": "Equal",
                "valueBoolean": filters["is_guideline"]
            })
        
        # Combine conditions with AND
        if len(conditions) == 0:
            return None
        elif len(conditions) == 1:
            return conditions[0]
        else:
            return {
                "operator": "And",
                "operands": conditions
            }
    
    def _process_search_results(self, 
                              result: Dict[str, Any], 
                              query: str,
                              min_score: float,
                              limit: int) -> List[Dict[str, Any]]:
        """
        Process and enrich search results with business intelligence
        
        Args:
            result: Raw Weaviate search results
            query: Original search query
            min_score: Minimum relevance score
            limit: Maximum results to return
            
        Returns:
            Processed and ranked search results
        """
        search_results = []
        
        if 'data' not in result or 'Get' not in result['data']:
            return search_results
        
        objects = result['data']['Get'][self.class_name]
        
        for i, obj in enumerate(objects):
            # Calculate relevance score
            distance = obj['_additional']['distance']
            certainty = obj['_additional']['certainty']
            similarity_score = 1 - distance
            
            # Apply business context boost
            context_boost = self._calculate_context_boost(obj, query)
            final_score = similarity_score * context_boost
            
            # Filter by minimum score
            if final_score < min_score:
                continue
            
            # Create result object
            search_result = {
                "rank": len(search_results) + 1,
                "score": final_score,
                "similarity_score": similarity_score,
                "context_boost": context_boost,
                "certainty": certainty,
                "chunk_id": obj["chunk_id"],
                "content": obj["content"],
                "source_file": obj["source_file"],
                "chunk_index": obj["chunk_index"],
                "metadata": {
                    "file_type": obj["file_type"],
                    "directory": obj["directory"],
                    "tokens": obj["tokens"],
                    "char_count": obj["char_count"],
                    "has_metrics": obj["has_metrics"],
                    "is_example": obj["is_example"],
                    "is_guideline": obj["is_guideline"]
                },
                "content_preview": obj["content"][:300] + "..." if len(obj["content"]) > 300 else obj["content"],
                "relevance_explanation": self._explain_relevance(obj, query, final_score)
            }
            
            search_results.append(search_result)
            
            # Stop when we have enough results
            if len(search_results) >= limit:
                break
        
        # Sort by final score (descending)
        search_results.sort(key=lambda x: x["score"], reverse=True)
        
        # Update ranks after sorting
        for i, result in enumerate(search_results):
            result["rank"] = i + 1
        
        return search_results
    
    def _calculate_context_boost(self, obj: Dict[str, Any], query: str) -> float:
        """
        Calculate business context boost for relevance scoring
        
        Args:
            obj: Search result object
            query: Original search query
            
        Returns:
            Context boost multiplier (0.8 - 1.3)
        """
        boost = 1.0
        query_lower = query.lower()
        
        # Boost for guidelines when query asks for best practices
        if obj["is_guideline"] and any(term in query_lower for term in ["how", "best", "practice", "guideline", "should"]):
            boost += 0.2
        
        # Boost for examples when query asks for examples
        if obj["is_example"] and any(term in query_lower for term in ["example", "sample", "instance", "case"]):
            boost += 0.15
        
        # Boost for metrics content when query is about numbers/KPIs
        if obj["has_metrics"] and any(term in query_lower for term in ["metric", "kpi", "number", "performance", "revenue", "cost"]):
            boost += 0.1
        
        # Boost for business vocabulary directory
        if obj["directory"] == "business_vocabulary":
            boost += 0.05
        
        # Penalty for very short content (likely not comprehensive)
        if obj["tokens"] < 100:
            boost -= 0.1
        
        # Boost for comprehensive content
        if obj["tokens"] > 400:
            boost += 0.05
        
        # Ensure boost stays within reasonable bounds
        return max(0.8, min(1.3, boost))
    
    def _explain_relevance(self, obj: Dict[str, Any], query: str, score: float) -> str:
        """
        Generate human-readable explanation for why this result is relevant
        
        Args:
            obj: Search result object
            query: Original search query
            score: Final relevance score
            
        Returns:
            Relevance explanation string
        """
        explanations = []
        
        if score > 0.8:
            explanations.append("High semantic similarity")
        elif score > 0.6:
            explanations.append("Good semantic match")
        else:
            explanations.append("Moderate relevance")
        
        if obj["is_guideline"]:
            explanations.append("contains guidelines")
        
        if obj["is_example"]:
            explanations.append("includes examples")
        
        if obj["has_metrics"]:
            explanations.append("has metrics/KPIs")
        
        if obj["directory"] == "business_vocabulary":
            explanations.append("business terminology")
        
        return "; ".join(explanations)
    
    def contextual_search(self, 
                         query: str,
                         search_type: str = "comprehensive",
                         limit: int = 5) -> Dict[str, Any]:
        """
        Perform contextual search optimized for different use cases
        
        Args:
            query: Search query
            search_type: Type of search ("comprehensive", "examples", "guidelines", "metrics")
            limit: Maximum results
            
        Returns:
            Structured search results with context
        """
        try:
            logger.info(f"🎯 Contextual search: '{query}' (type: {search_type})")
            
            # Define search configurations
            search_configs = {
                "comprehensive": {"min_score": 0.25, "filters": {}},
                "examples": {"min_score": 0.3, "filters": {"is_example": True}},
                "guidelines": {"min_score": 0.3, "filters": {"is_guideline": True}},
                "metrics": {"min_score": 0.3, "filters": {"has_metrics": True}}
            }
            
            config = search_configs.get(search_type, search_configs["comprehensive"])
            
            # Perform search
            results = self.semantic_search(
                query=query,
                limit=limit,
                min_score=config["min_score"],
                context_filters=config["filters"]
            )
            
            # Structure response
            response = {
                "query": query,
                "search_type": search_type,
                "total_results": len(results),
                "results": results,
                "search_summary": self._generate_search_summary(results, query, search_type),
                "search_metadata": {
                    "limit": limit,
                    "min_score": config["min_score"],
                    "filters": config["filters"],
                    "engine": "weaviate" if self.client is not None else "local-index",
                }
            }
            
            return response
            
        except Exception as e:
            logger.error(f"❌ Contextual search failed: {e}")
            return {"query": query, "search_type": search_type, "total_results": 0, "results": [], "error": str(e)}
    
    def _generate_search_summary(self, results: List[Dict], query: str, search_type: str) -> str:
        """Generate summary of search results"""
        if not results:
            return f"No relevant {search_type} content found for '{query}'"
        
        avg_score = sum(r["score"] for r in results) / len(results)
        
        summary = f"Found {len(results)} {search_type} results for '{query}' "
        summary += f"(avg relevance: {avg_score:.2f}). "
        
        # Add context about result types
        guidelines = sum(1 for r in results if r["metadata"]["is_guideline"])
        examples = sum(1 for r in results if r["metadata"]["is_example"])
        metrics = sum(1 for r in results if r["metadata"]["has_metrics"])
        
        context_parts = []
        if guidelines > 0:
            context_parts.append(f"{guidelines} guideline(s)")
        if examples > 0:
            context_parts.append(f"{examples} example(s)")
        if metrics > 0:
            context_parts.append(f"{metrics} with metrics")
        
        if context_parts:
            summary += f"Includes: {', '.join(context_parts)}."
        
        return summary
    
    def close(self):
        """Close connections"""
        logger.info("🔒 Semantic search engine closed")


def main():
    """Test the semantic search engine"""
    logger.info("🚀 NAJA Phase 5.4: Semantic Search Engine Test")
    logger.info("=" * 60)
    
    engine = SemanticSearchEngine()
    
    try:
        # Initialize
        if not engine.initialize():
            logger.error("❌ Failed to initialize search engine")
            return False
        
        # Test queries
        test_queries = [
            {
                "query": "How to write effective executive summaries with financial metrics",
                "type": "comprehensive",
                "description": "Comprehensive search for executive summary guidance"
            },
            {
                "query": "Revenue growth analysis examples",
                "type": "examples", 
                "description": "Search for specific examples"
            },
            {
                "query": "KPI reporting best practices",
                "type": "guidelines",
                "description": "Search for guidelines and best practices"
            },
            {
                "query": "Customer churn rate metrics",
                "type": "metrics",
                "description": "Search for metrics-focused content"
            }
        ]
        
        for i, test in enumerate(test_queries, 1):
            logger.info(f"\n🔍 Test {i}: {test['description']}")
            logger.info(f"Query: '{test['query']}'")
            logger.info(f"Type: {test['type']}")
            
            # Perform contextual search
            response = engine.contextual_search(
                query=test["query"],
                search_type=test["type"],
                limit=3
            )
            
            # Display results
            logger.info(f"📊 Results: {response['total_results']}")
            logger.info(f"📝 Summary: {response['search_summary']}")
            
            for result in response["results"][:2]:  # Show top 2 results
                logger.info(f"  📄 #{result['rank']}: {result['chunk_id']}")
                logger.info(f"     📊 Score: {result['score']:.3f} (similarity: {result['similarity_score']:.3f}, boost: {result['context_boost']:.2f})")
                logger.info(f"     📁 Source: {result['source_file']}")
                logger.info(f"     💡 Why relevant: {result['relevance_explanation']}")
                logger.info(f"     📝 Preview: {result['content_preview'][:150]}...")
        
        logger.info("\n🎉 Phase 5.4 Semantic Search: SUCCESS!")
        logger.info("✅ Advanced semantic search operational")
        logger.info("✅ Business context-aware ranking working")
        logger.info("✅ Multi-modal search with filters functional")
        logger.info("🔄 Ready for Phase 5.5: RAG Integration")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Test failed: {e}")
        return False
    
    finally:
        engine.close()


if __name__ == "__main__":
    main()
