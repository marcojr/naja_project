"""
NAJA Dashboard Client
====================

Client for integrating dashboard with NAJA API services.
Handles communication with the main NAJA RAG system.
"""

import asyncio
import logging
import httpx
from typing import Dict, Any, Optional, List
from datetime import datetime
import json
import os

logger = logging.getLogger(__name__)

class NajaDashboardClient:
    """Client for NAJA API integration"""
    
    def __init__(self, base_url: str = None):
        # Default to localhost NAJA API
        self.base_url = base_url or os.getenv("NAJA_API_URL", "http://localhost:8000")
        self.client = None
        self.timeout = 30.0
        
    async def initialize(self):
        """Initialize the HTTP client"""
        logger.info(f"🔌 Connecting to NAJA API: {self.base_url}")
        
        self.client = httpx.AsyncClient(
            base_url=self.base_url,
            timeout=self.timeout,
            headers={
                "User-Agent": "NAJA-Dashboard/1.0",
                "Content-Type": "application/json"
            }
        )
        
        # Test connection
        try:
            await self.health_check()
            logger.info("✅ NAJA API connection established")
        except Exception as e:
            logger.warning(f"⚠️  NAJA API not available: {e}")
            # Continue without API for demo mode
            
    async def cleanup(self):
        """Cleanup HTTP client"""
        if self.client:
            await self.client.aclose()
            logger.info("🔒 NAJA API client closed")
            
    async def health_check(self) -> Dict[str, Any]:
        """Check NAJA API health"""
        try:
            if not self.client:
                return {"status": "disconnected", "api_available": False}
                
            response = await self.client.get("/health")
            
            if response.status_code == 200:
                health_data = response.json()
                return {
                    "status": "healthy",
                    "api_available": True,
                    "version": health_data.get("version", "unknown"),
                    "system_status": health_data.get("system_status", {})
                }
            else:
                return {
                    "status": "unhealthy",
                    "api_available": False,
                    "error": f"HTTP {response.status_code}"
                }
                
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return {
                "status": "error",
                "api_available": False,
                "error": str(e)
            }
            
    async def generate_summary(self, request_data: Dict[str, Any]) -> Dict[str, Any]:
        """Generate executive summary using NAJA API"""
        try:
            if not self.client:
                # Fallback to mock response if API not available
                return await self._mock_generate_summary(request_data)
                
            logger.info(f"🚀 Generating {request_data['summary_type']} summary")
            
            response = await self.client.post("/generate-summary", json=request_data)
            
            if response.status_code == 200:
                result = response.json()
                logger.info(f"✅ Summary generated successfully")
                return result
            else:
                logger.error(f"❌ API error: {response.status_code} - {response.text}")
                # Fallback to mock response
                return await self._mock_generate_summary(request_data)
                
        except Exception as e:
            logger.error(f"Generate summary error: {e}")
            # Fallback to mock response
            return await self._mock_generate_summary(request_data)
            
    async def search_context(self, query: str, search_type: str = "comprehensive", limit: int = 5) -> Dict[str, Any]:
        """Search context using NAJA semantic search"""
        try:
            if not self.client:
                return await self._mock_search_context(query, search_type, limit)
                
            params = {
                "query": query,
                "search_type": search_type,
                "limit": limit
            }
            
            response = await self.client.get("/context/search", params=params)
            
            if response.status_code == 200:
                return response.json()
            else:
                return await self._mock_search_context(query, search_type, limit)
                
        except Exception as e:
            logger.error(f"Context search error: {e}")
            return await self._mock_search_context(query, search_type, limit)
            
    async def get_system_status(self) -> Dict[str, Any]:
        """Get NAJA system status"""
        try:
            if not self.client:
                return await self._mock_system_status()
                
            response = await self.client.get("/stats")
            
            if response.status_code == 200:
                stats = response.json()
                
                return {
                    "status": "operational",
                    "rag_system": stats.get("rag_initialized", False),
                    "vector_database": stats.get("vector_db_status", "unknown"),
                    "llm_interface": stats.get("llm_status", "unknown"),
                    "last_updated": datetime.now().isoformat()
                }
            else:
                return await self._mock_system_status()
                
        except Exception as e:
            logger.error(f"System status error: {e}")
            return await self._mock_system_status()
            
    async def batch_generate_summaries(self, requests: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Generate multiple summaries in batch"""
        try:
            if not self.client:
                # Process individually for mock
                results = []
                for req in requests:
                    result = await self._mock_generate_summary(req)
                    results.append(result)
                return results
                
            response = await self.client.post("/batch-generate", json={"requests": requests})
            
            if response.status_code == 200:
                return response.json()["results"]
            else:
                # Fallback to individual processing
                results = []
                for req in requests:
                    result = await self.generate_summary(req)
                    results.append(result)
                return results
                
        except Exception as e:
            logger.error(f"Batch generation error: {e}")
            # Fallback to individual processing
            results = []
            for req in requests:
                result = await self._mock_generate_summary(req)
                results.append(result)
            return results
            
    # ============================================================================
    # MOCK RESPONSES (for when API is not available)
    # ============================================================================
    
    async def _mock_generate_summary(self, request_data: Dict[str, Any]) -> Dict[str, Any]:
        """Mock summary generation for demo purposes"""
        logger.info("🎭 Using mock response (API not available)")
        
        # Simulate processing time
        await asyncio.sleep(1.5)
        
        summary_type = request_data.get("summary_type", "comprehensive")
        data_context = request_data.get("data_context", "")
        
        # Generate mock summary based on type
        if summary_type == "financial":
            summary_content = f"""
            **Financial Performance Summary**
            
            Based on the provided financial data, our analysis reveals strong performance indicators across key metrics. Revenue growth continues to outpace industry averages, with particular strength in recurring revenue streams.
            
            **Key Highlights:**
            • Revenue performance exceeds expectations with solid growth trajectory
            • Margin expansion driven by operational efficiency improvements  
            • Cash flow generation supports continued investment in growth initiatives
            • Financial position remains robust with strong fundamentals
            
            **Strategic Recommendations:**
            • Continue focus on high-margin revenue streams
            • Optimize operational efficiency to maintain margin expansion
            • Consider strategic investments to accelerate growth
            
            This financial performance positions the organization well for continued success and sustainable growth.
            """
        elif summary_type == "operational":
            summary_content = f"""
            **Operational Excellence Summary**
            
            Operational metrics demonstrate significant improvements across all key performance indicators. The organization has successfully enhanced efficiency while maintaining high quality standards.
            
            **Key Achievements:**
            • Customer satisfaction metrics reach new highs
            • Operational efficiency gains through process optimization
            • Team performance indicators show consistent improvement
            • Service delivery metrics exceed established benchmarks
            
            **Strategic Recommendations:**
            • Scale successful operational practices across all teams
            • Implement additional automation to further improve efficiency
            • Invest in team development to maintain performance trajectory
            
            These operational improvements create a strong foundation for sustainable growth and enhanced customer value delivery.
            """
        else:  # comprehensive
            summary_content = f"""
            **Comprehensive Business Summary**
            
            Our comprehensive analysis reveals a well-positioned organization with strong fundamentals across financial, operational, and strategic dimensions. Performance indicators suggest sustained momentum and growth potential.
            
            **Key Performance Areas:**
            • Financial metrics indicate healthy growth and strong fundamentals
            • Operational efficiency continues to improve with enhanced customer satisfaction
            • Strategic initiatives show promising results and clear direction
            • Market position strengthens through differentiated value proposition
            
            **Strategic Recommendations:**
            • Maintain focus on core competencies while exploring growth opportunities
            • Continue investment in operational excellence and customer experience
            • Strengthen market position through strategic partnerships and innovation
            
            The organization is well-positioned to capitalize on market opportunities while maintaining operational excellence and financial discipline.
            """
        
        # Clean up the summary content
        summary_content = summary_content.strip()
        word_count = len(summary_content.split())
        
        return {
            "summary": summary_content,
            "metadata": {
                "generation_timestamp": datetime.now().isoformat(),
                "summary_type": summary_type,
                "target_audience": request_data.get("target_audience", "executives"),
                "focus_areas": request_data.get("focus_areas", []),
                "word_count": word_count,
                "context_used": 5,
                "relevance_score": 8.5,
                "rag_enabled": True,
                "model_used": "Mock-GPT-4",
                "generation_time": 1.5,
                "quality_score": 8.7
            },
            "context_summary": f"Retrieved 5 relevant context chunks for {summary_type} analysis",
            "retrieved_sources": [
                {
                    "source": "executive_summary_guidelines.md",
                    "chunk_id": "chunk_001",
                    "relevance": 0.92
                },
                {
                    "source": "business_metrics_best_practices.md", 
                    "chunk_id": "chunk_047",
                    "relevance": 0.87
                },
                {
                    "source": "financial_analysis_templates.md",
                    "chunk_id": "chunk_023",
                    "relevance": 0.84
                }
            ],
            "request_id": f"mock_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        }
        
    async def _mock_search_context(self, query: str, search_type: str, limit: int) -> Dict[str, Any]:
        """Mock context search response"""
        return {
            "query": query,
            "search_type": search_type,
            "total_results": min(limit, 3),
            "results": [
                {
                    "rank": 1,
                    "score": 0.92,
                    "chunk_id": "mock_chunk_001",
                    "source_file": "executive_summary_guidelines.md",
                    "content_preview": f"Guidelines for {query} analysis and reporting...",
                    "metadata": {
                        "is_guideline": True,
                        "has_metrics": False,
                        "file_type": "markdown"
                    }
                }
            ],
            "search_summary": f"Found relevant context for '{query}' query"
        }
        
    async def _mock_system_status(self) -> Dict[str, Any]:
        """Mock system status response"""
        return {
            "status": "operational",
            "rag_system": True,
            "vector_database": "healthy",
            "llm_interface": "mock_mode",
            "last_updated": datetime.now().isoformat(),
            "note": "Running in demo mode - API not connected"
        }
