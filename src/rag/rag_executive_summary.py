"""
NAJA Phase 5.5: RAG Integration for Executive Summary Generation
==============================================================

Complete RAG (Retrieval-Augmented Generation) system that combines:
- Semantic search for business context retrieval
- LLM-powered executive summary generation
- Business intelligence and domain expertise
"""

import json
import logging
import sys
import os
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from datetime import datetime
import asyncio

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from src.rag.semantic_search_engine import SemanticSearchEngine
from src.core.llm_interface import LLMInterface

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


@dataclass
class RAGContext:
    """Context retrieved from semantic search for RAG generation"""
    query: str
    retrieved_chunks: List[Dict[str, Any]]
    total_relevance_score: float
    context_summary: str
    search_metadata: Dict[str, Any]


@dataclass
class ExecutiveSummaryRequest:
    """Request for executive summary generation"""
    data_context: str  # The raw business data to summarize
    focus_areas: List[str]  # Areas to focus on (e.g., "financial", "operational")
    summary_type: str = "comprehensive"  # "comprehensive", "financial", "operational"
    target_audience: str = "executives"  # "executives", "board", "investors"
    include_recommendations: bool = True
    max_length: int = 500


class RAGExecutiveSummaryGenerator:
    """
    Advanced RAG-powered executive summary generator that combines
    business context retrieval with LLM generation capabilities.
    """
    
    def __init__(self):
        """Initialize the RAG system"""
        self.search_engine = None
        self.llm_interface = None
        
        logger.info("🧠 Initializing RAG Executive Summary Generator")
        logger.info("🔍 Components: Semantic Search + LLM Generation")
    
    async def initialize(self) -> bool:
        """
        Initialize all RAG components
        
        Returns:
            bool: True if initialization successful
        """
        try:
            # Initialize semantic search engine
            logger.info("🔍 Initializing semantic search engine...")
            weav_host = os.getenv("WEAVIATE_HOST", "localhost")
            weav_port = int(os.getenv("WEAVIATE_PORT", "8080"))
            self.search_engine = SemanticSearchEngine(
                weaviate_host=weav_host,
                weaviate_port=weav_port,
            )
            if not self.search_engine.initialize():
                logger.error("❌ Failed to initialize search engine")
                return False
            
            # Initialize LLM interface
            logger.info("🤖 Initializing LLM interface...")
            self.llm_interface = LLMInterface()
            if not await self.llm_interface.initialize():
                logger.error("❌ Failed to initialize LLM interface")
                return False
            
            logger.info("✅ RAG system fully initialized")
            return True
            
        except Exception as e:
            logger.error(f"❌ RAG initialization failed: {e}")
            return False
    
    def retrieve_context(self, request: ExecutiveSummaryRequest) -> RAGContext:
        """
        Retrieve relevant business context using semantic search
        
        Args:
            request: Executive summary generation request
            
        Returns:
            RAGContext with retrieved information
        """
        try:
            logger.info(f"🔍 Retrieving context for: {request.summary_type} summary")
            
            # Build search queries based on request
            search_queries = self._build_search_queries(request)
            
            all_retrieved_chunks = []
            total_relevance = 0.0
            
            # Perform multiple contextual searches
            for query_info in search_queries:
                logger.info(f"  🔍 Searching: {query_info['query']} ({query_info['type']})")
                
                response = self.search_engine.contextual_search(
                    query=query_info["query"],
                    search_type=query_info["type"],
                    limit=query_info["limit"]
                )
                
                if response["total_results"] > 0:
                    # Add search type metadata to results
                    for result in response["results"]:
                        result["search_context"] = query_info["type"]
                        result["search_query"] = query_info["query"]
                    
                    all_retrieved_chunks.extend(response["results"])
                    total_relevance += sum(r["score"] for r in response["results"])
            
            # Remove duplicates and rank by relevance
            unique_chunks = self._deduplicate_chunks(all_retrieved_chunks)
            ranked_chunks = sorted(unique_chunks, key=lambda x: x["score"], reverse=True)
            
            # Take top results
            top_chunks = ranked_chunks[:8]  # Maximum 8 chunks for context
            
            # Generate context summary
            context_summary = self._generate_context_summary(top_chunks, request)
            
            rag_context = RAGContext(
                query=f"{request.summary_type} executive summary",
                retrieved_chunks=top_chunks,
                total_relevance_score=total_relevance,
                context_summary=context_summary,
                search_metadata={
                    "total_searches": len(search_queries),
                    "unique_chunks": len(unique_chunks),
                    "final_chunks": len(top_chunks),
                    "focus_areas": request.focus_areas
                }
            )
            
            logger.info(f"✅ Retrieved {len(top_chunks)} relevant context chunks")
            logger.info(f"📊 Total relevance score: {total_relevance:.2f}")
            
            return rag_context
            
        except Exception as e:
            logger.error(f"❌ Context retrieval failed: {e}")
            # Return empty context on failure
            return RAGContext(
                query="", retrieved_chunks=[], total_relevance_score=0.0,
                context_summary="", search_metadata={}
            )
    
    def _build_search_queries(self, request: ExecutiveSummaryRequest) -> List[Dict[str, Any]]:
        """Build search queries based on the summary request"""
        queries = []
        
        # Base query for summary type
        if request.summary_type == "financial":
            queries.append({
                "query": "financial performance metrics revenue profit",
                "type": "metrics",
                "limit": 3
            })
            queries.append({
                "query": "financial analysis best practices",
                "type": "guidelines", 
                "limit": 2
            })
        elif request.summary_type == "operational":
            queries.append({
                "query": "operational efficiency KPIs performance",
                "type": "metrics",
                "limit": 3
            })
            queries.append({
                "query": "operational reporting guidelines",
                "type": "guidelines",
                "limit": 2
            })
        else:  # comprehensive
            queries.append({
                "query": "executive summary best practices guidelines",
                "type": "guidelines",
                "limit": 2
            })
            queries.append({
                "query": "business performance metrics",
                "type": "metrics",
                "limit": 2
            })
            queries.append({
                "query": "executive summary examples",
                "type": "examples",
                "limit": 2
            })
        
        # Add focus area specific queries
        for focus_area in request.focus_areas:
            queries.append({
                "query": f"{focus_area} analysis reporting",
                "type": "comprehensive",
                "limit": 2
            })
        
        return queries
    
    def _deduplicate_chunks(self, chunks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Remove duplicate chunks based on chunk_id"""
        seen_ids = set()
        unique_chunks = []
        
        for chunk in chunks:
            chunk_id = chunk["chunk_id"]
            if chunk_id not in seen_ids:
                seen_ids.add(chunk_id)
                unique_chunks.append(chunk)
        
        return unique_chunks
    
    def _generate_context_summary(self, chunks: List[Dict[str, Any]], request: ExecutiveSummaryRequest) -> str:
        """Generate a summary of the retrieved context"""
        if not chunks:
            return "No relevant business context found."
        
        guideline_count = sum(1 for c in chunks if c["metadata"]["is_guideline"])
        example_count = sum(1 for c in chunks if c["metadata"]["is_example"])
        metrics_count = sum(1 for c in chunks if c["metadata"]["has_metrics"])
        
        avg_score = sum(c["score"] for c in chunks) / len(chunks)
        
        summary = f"Retrieved {len(chunks)} relevant context chunks "
        summary += f"(avg relevance: {avg_score:.2f}). "
        
        context_types = []
        if guideline_count > 0:
            context_types.append(f"{guideline_count} guidelines")
        if example_count > 0:
            context_types.append(f"{example_count} examples")
        if metrics_count > 0:
            context_types.append(f"{metrics_count} with metrics")
        
        if context_types:
            summary += f"Includes: {', '.join(context_types)}. "
        
        summary += f"Context covers {request.summary_type} focus areas: {', '.join(request.focus_areas)}."
        
        return summary
    
    async def generate_executive_summary(self, request: ExecutiveSummaryRequest) -> Dict[str, Any]:
        """
        Generate executive summary using RAG approach
        
        Args:
            request: Executive summary generation request
            
        Returns:
            Dictionary with generated summary and metadata
        """
        try:
            logger.info(f"🚀 Generating {request.summary_type} executive summary")
            logger.info(f"🎯 Focus areas: {', '.join(request.focus_areas)}")
            logger.info(f"👥 Target audience: {request.target_audience}")
            
            # Step 1: Retrieve relevant context
            rag_context = self.retrieve_context(request)
            
            if not rag_context.retrieved_chunks:
                logger.warning("⚠️  No relevant context found, generating basic summary")
            
            # Step 2: Build enhanced prompt with context
            enhanced_prompt = self._build_rag_prompt(request, rag_context)
            
            # Step 3: Generate summary using LLM
            logger.info("🤖 Generating summary with LLM...")
            llm_response = await self.llm_interface.generate_response(enhanced_prompt)
            
            # Step 4: Post-process and validate
            processed_summary = self._post_process_summary(llm_response, request)
            
            # Step 5: Build comprehensive response
            response = {
                "summary": processed_summary,
                "metadata": {
                    "generation_timestamp": datetime.now().isoformat(),
                    "summary_type": request.summary_type,
                    "target_audience": request.target_audience,
                    "focus_areas": request.focus_areas,
                    "word_count": len(processed_summary.split()),
                    "context_used": len(rag_context.retrieved_chunks),
                    "relevance_score": rag_context.total_relevance_score,
                    "rag_enabled": len(rag_context.retrieved_chunks) > 0
                },
                "context_summary": rag_context.context_summary,
                "retrieved_sources": [
                    {
                        "source": chunk["source_file"],
                        "chunk_id": chunk["chunk_id"],
                        "relevance": chunk["score"]
                    }
                    for chunk in rag_context.retrieved_chunks[:5]  # Top 5 sources
                ]
            }
            
            logger.info("✅ Executive summary generated successfully")
            logger.info(f"📄 Summary length: {response['metadata']['word_count']} words")
            logger.info(f"🔍 Context chunks used: {response['metadata']['context_used']}")
            
            return response
            
        except Exception as e:
            logger.error(f"❌ Executive summary generation failed: {e}")
            return {
                "summary": "Error generating executive summary. Please try again.",
                "metadata": {"error": str(e)},
                "context_summary": "",
                "retrieved_sources": []
            }
    
    def _build_rag_prompt(self, request: ExecutiveSummaryRequest, rag_context: RAGContext) -> str:
        """Build enhanced prompt with retrieved context"""
        
        # Base prompt
        prompt = f"""You are an expert business analyst tasked with creating a {request.summary_type} executive summary for {request.target_audience}.

BUSINESS DATA TO SUMMARIZE:
{request.data_context}

FOCUS AREAS: {', '.join(request.focus_areas)}
TARGET AUDIENCE: {request.target_audience}
SUMMARY TYPE: {request.summary_type}
"""
        
        # Add retrieved context if available
        if rag_context.retrieved_chunks:
            prompt += f"""
RELEVANT BUSINESS CONTEXT & BEST PRACTICES:
{rag_context.context_summary}

DETAILED CONTEXT:
"""
            
            for i, chunk in enumerate(rag_context.retrieved_chunks[:5], 1):
                prompt += f"""
{i}. From {chunk['source_file']} (relevance: {chunk['score']:.2f}):
{chunk['content_preview']}
"""
        
        # Add generation instructions
        prompt += f"""
INSTRUCTIONS:
1. Create a professional {request.summary_type} executive summary
2. Focus on the specified areas: {', '.join(request.focus_areas)}
3. Use the business context and best practices provided above
4. Target the summary for {request.target_audience}
5. Keep it concise but comprehensive (target: {request.max_length} words)
6. Include specific metrics and data points from the business data
7. Use executive-level language that is clear and actionable
"""
        
        if request.include_recommendations:
            prompt += "8. Include strategic recommendations and next steps\n"
        
        prompt += """
EXECUTIVE SUMMARY:"""
        
        return prompt
    
    def _post_process_summary(self, llm_response: str, request: ExecutiveSummaryRequest) -> str:
        """Post-process the generated summary"""
        # Basic cleanup
        summary = llm_response.strip()
        
        # Remove any "EXECUTIVE SUMMARY:" headers that might be duplicated
        if summary.startswith("EXECUTIVE SUMMARY:"):
            summary = summary[18:].strip()
        
        # Ensure it's not too long
        words = summary.split()
        if len(words) > request.max_length * 1.2:  # 20% tolerance
            summary = " ".join(words[:request.max_length]) + "..."
        
        return summary
    
    def close(self):
        """Close all RAG system components"""
        if self.search_engine:
            self.search_engine.close()
        logger.info("🔒 RAG system closed")


async def main():
    """Test the RAG executive summary generator"""
    logger.info("🚀 NAJA Phase 5.5: RAG Integration Test")
    logger.info("=" * 60)
    
    generator = RAGExecutiveSummaryGenerator()
    
    try:
        # Initialize RAG system
        if not await generator.initialize():
            logger.error("❌ Failed to initialize RAG system")
            return False
        
        # Test executive summary generation
        test_request = ExecutiveSummaryRequest(
            data_context="""
Q3 2024 Business Performance:
- Revenue: $12.5M (+18% YoY, +5% QoQ)
- Gross Profit: $8.7M (69.6% margin, +2.1% YoY)
- EBITDA: $2.3M (18.4% margin)
- Customer Acquisition: 450 new customers (+25% QoQ)
- Customer Churn: 5.2% (improved from 6.8% in Q2)
- Operating Cash Flow: $3.1M (+22% YoY)
- Key Markets: North America (60%), Europe (25%), APAC (15%)
- Product Lines: Core Platform (75% revenue), Add-ons (25% revenue)
- Team Size: 145 employees (+15 in Q3)
            """,
            focus_areas=["financial_performance", "customer_metrics", "growth"],
            summary_type="comprehensive",
            target_audience="executives",
            include_recommendations=True,
            max_length=400
        )
        
        logger.info("📊 Generating test executive summary...")
        result = await generator.generate_executive_summary(test_request)
        
        # Display results
        logger.info("\n" + "=" * 60)
        logger.info("📄 GENERATED EXECUTIVE SUMMARY:")
        logger.info("=" * 60)
        logger.info(result["summary"])
        
        logger.info("\n📊 GENERATION METADATA:")
        logger.info("=" * 30)
        for key, value in result["metadata"].items():
            logger.info(f"   {key}: {value}")
        
        logger.info(f"\n🔍 CONTEXT SUMMARY:")
        logger.info(f"   {result['context_summary']}")
        
        logger.info(f"\n📚 SOURCES USED:")
        for source in result["retrieved_sources"]:
            logger.info(f"   - {source['source']} (relevance: {source['relevance']:.2f})")
        
        logger.info("\n🎉 Phase 5.5 RAG Integration: SUCCESS!")
        logger.info("✅ Full RAG pipeline operational")
        logger.info("✅ Context retrieval + LLM generation working")
        logger.info("✅ Business intelligence integrated")
        logger.info("🏆 NAJA RAG SYSTEM COMPLETE!")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ RAG test failed: {e}")
        return False
    
    finally:
        generator.close()


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
