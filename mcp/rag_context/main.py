"""
RAG Context Service - MCP System
Handles data indexing, vector storage and semantic search
"""
import logging
import asyncio
import json
import hashlib
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from contextlib import asynccontextmanager
import httpx
from fastapi import FastAPI, HTTPException, BackgroundTasks, Query
from fastapi.middleware.cors import CORSMiddleware
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# Import MCP contracts
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from contracts.data_types import BusinessDataType
from contracts.service_interfaces import (
    IndexDataRequest, IndexDataResponse, SearchDataRequest, SearchResult,
    ServiceRegistration, ServiceStatus, ProcessingStatus, ServiceType
)
from contracts.settings import RAGContextSettings

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DocumentStore:
    """Simple in-memory document storage with vector indexing"""
    
    def __init__(self):
        self.documents: Dict[str, Dict[str, Any]] = {}
        self.vectors: Dict[str, np.ndarray] = {}
        self.vectorizer = TfidfVectorizer(
            max_features=1000,
            stop_words='english',
            ngram_range=(1, 2)
        )
        self.is_fitted = False
        self.index_stats = {
            "total_documents": 0,
            "total_vectors": 0,
            "last_indexed": None
        }
    
    def _extract_text_content(self, content: Dict[str, Any]) -> str:
        """Extract searchable text from document content"""
        text_parts = []
        
        def extract_strings(obj):
            if isinstance(obj, str):
                text_parts.append(obj)
            elif isinstance(obj, dict):
                for value in obj.values():
                    extract_strings(value)
            elif isinstance(obj, list):
                for item in obj:
                    extract_strings(item)
        
        extract_strings(content)
        return " ".join(text_parts)
    
    def _generate_document_id(self, content: Dict[str, Any], metadata: Any) -> str:
        """Generate unique document ID based on content"""
        content_str = json.dumps(content, sort_keys=True)
        metadata_str = f"{metadata.data_type}_{metadata.source}_{metadata.version}"
        combined = f"{content_str}_{metadata_str}"
        return hashlib.md5(combined.encode()).hexdigest()
    
    def add_document(self, metadata: Any, content: Dict[str, Any]) -> str:
        """Add document to store and update vector index"""
        doc_id = self._generate_document_id(content, metadata)
        
        # Store document
        self.documents[doc_id] = {
            "metadata": metadata,
            "content": content,
            "indexed_at": datetime.now(),
            "text_content": self._extract_text_content(content)
        }
        
        # Update vector index
        self._rebuild_vector_index()
        
        # Update stats
        self.index_stats["total_documents"] = len(self.documents)
        self.index_stats["total_vectors"] = len(self.vectors)
        self.index_stats["last_indexed"] = datetime.now()
        
        logger.info(f"Added document {doc_id} to index")
        return doc_id
    
    def _rebuild_vector_index(self):
        """Rebuild the vector index with all documents"""
        if not self.documents:
            return
        
        # Extract all text content
        doc_ids = list(self.documents.keys())
        texts = [self.documents[doc_id]["text_content"] for doc_id in doc_ids]
        
        # Fit and transform
        if not self.is_fitted:
            vectors = self.vectorizer.fit_transform(texts)
            self.is_fitted = True
        else:
            vectors = self.vectorizer.transform(texts)
        
        # Store vectors
        for i, doc_id in enumerate(doc_ids):
            self.vectors[doc_id] = vectors[i].toarray().flatten()
    
    def search(self, query: str, data_types: Optional[List[BusinessDataType]] = None,
               limit: int = 10, similarity_threshold: float = 0.1) -> List[Tuple[str, float]]:
        """Search documents by query and return ranked results"""
        if not self.documents or not self.is_fitted:
            return []
        
        # Transform query
        query_vector = self.vectorizer.transform([query]).toarray().flatten()
        
        # Calculate similarities
        results = []
        for doc_id, doc_vector in self.vectors.items():
            similarity = cosine_similarity([query_vector], [doc_vector])[0][0]
            
            # Apply filters
            if similarity < similarity_threshold:
                continue
            
            if data_types:
                doc_type = self.documents[doc_id]["metadata"].data_type
                if doc_type not in data_types:
                    continue
            
            results.append((doc_id, similarity))
        
        # Sort by similarity and limit
        results.sort(key=lambda x: x[1], reverse=True)
        return results[:limit]
    
    def get_document(self, doc_id: str) -> Optional[Dict[str, Any]]:
        """Get document by ID"""
        return self.documents.get(doc_id)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get index statistics"""
        return self.index_stats.copy()

class RAGContextService:
    """RAG Context service for indexing and searching business data"""
    
    def __init__(self):
        self.document_store = DocumentStore()
        self.request_history: Dict[str, Any] = {}
    
    async def index_data(self, request: IndexDataRequest) -> IndexDataResponse:
        """Index data for retrieval"""
        request_id = request.request_id
        
        try:
            logger.info(f"Indexing data request: {request_id}")
            
            # Store request start
            self.request_history[request_id] = {
                "start_time": datetime.now(),
                "operation": "index",
                "status": ProcessingStatus.PROCESSING
            }
            
            # Add document to store
            doc_id = self.document_store.add_document(request.metadata, request.content)
            
            # Calculate processing time
            processing_time = (datetime.now() - self.request_history[request_id]["start_time"]).total_seconds()
            
            # Update history
            self.request_history[request_id].update({
                "end_time": datetime.now(),
                "status": ProcessingStatus.COMPLETED,
                "document_id": doc_id
            })
            
            logger.info(f"Successfully indexed data request: {request_id}")
            
            return IndexDataResponse(
                request_id=request_id,
                status=ProcessingStatus.COMPLETED,
                document_id=doc_id,
                index_location=f"memory://{doc_id}",
                embedding_dimensions=1000,  # TF-IDF features
                processing_time_ms=int(processing_time * 1000)
            )
            
        except Exception as e:
            error_msg = str(e)
            logger.error(f"Error indexing data request {request_id}: {error_msg}")
            
            # Update history with error
            if request_id in self.request_history:
                processing_time = (datetime.now() - self.request_history[request_id]["start_time"]).total_seconds()
                self.request_history[request_id].update({
                    "end_time": datetime.now(),
                    "status": ProcessingStatus.FAILED,
                    "error": error_msg
                })
            
            return IndexDataResponse(
                request_id=request_id,
                status=ProcessingStatus.FAILED,
                message=error_msg,
                processing_time_ms=int(processing_time * 1000) if request_id in self.request_history else 0
            )
    
    async def search_data(self, request: SearchDataRequest) -> Dict[str, Any]:
        """Search indexed data"""
        request_id = request.request_id
        
        try:
            logger.info(f"Searching data request: {request_id}")
            
            # Store request start
            self.request_history[request_id] = {
                "start_time": datetime.now(),
                "operation": "search",
                "query": request.query,
                "status": ProcessingStatus.PROCESSING
            }
            
            # Perform search
            search_results = self.document_store.search(
                query=request.query,
                data_types=request.data_types,
                limit=request.limit or 10,
                similarity_threshold=request.similarity_threshold or 0.1
            )
            
            # Build response
            results = []
            for doc_id, similarity in search_results:
                doc = self.document_store.get_document(doc_id)
                if doc:
                    result = SearchResult(
                        document_id=doc_id,
                        metadata=doc["metadata"],
                        content=doc["content"],
                        similarity_score=similarity
                    )
                    results.append(result)
            
            # Calculate processing time
            processing_time = (datetime.now() - self.request_history[request_id]["start_time"]).total_seconds()
            
            # Update history
            self.request_history[request_id].update({
                "end_time": datetime.now(),
                "status": ProcessingStatus.COMPLETED,
                "results_count": len(results)
            })
            
            logger.info(f"Found {len(results)} results for query: {request.query}")
            
            return {
                "request_id": request_id,
                "status": ProcessingStatus.COMPLETED,
                "results": results,
                "total_results": len(results),
                "query": request.query,
                "processing_time_ms": int(processing_time * 1000)
            }
            
        except Exception as e:
            error_msg = str(e)
            logger.error(f"Error searching data request {request_id}: {error_msg}")
            
            # Update history with error
            if request_id in self.request_history:
                processing_time = (datetime.now() - self.request_history[request_id]["start_time"]).total_seconds()
                self.request_history[request_id].update({
                    "end_time": datetime.now(),
                    "status": ProcessingStatus.FAILED,
                    "error": error_msg
                })
            
            return {
                "request_id": request_id,
                "status": ProcessingStatus.FAILED,
                "message": error_msg,
                "results": [],
                "total_results": 0,
                "processing_time_ms": int(processing_time * 1000) if request_id in self.request_history else 0
            }

# Global service instance
rag_service = RAGContextService()
settings = RAGContextSettings()

# Service registration with Service Registry
async def register_with_service_registry():
    """Register this service with the Service Registry"""
    registration = ServiceRegistration(
        service_id=f"rag-context-{settings.service_port}",
        service_type=ServiceType.RAG_CONTEXT,
        host=settings.service_host,
        port=settings.service_port,
        endpoints={
            "index": f"http://{settings.service_host}:{settings.service_port}/index",
            "search": f"http://{settings.service_host}:{settings.service_port}/search",
            "health": f"http://{settings.service_host}:{settings.service_port}/health",
            "status": f"http://{settings.service_host}:{settings.service_port}/status"
        },
        metadata={
            "version": "1.0.0",
            "supported_data_types": [dt.value for dt in BusinessDataType],
            "vector_dimensions": 1000,
            "search_algorithm": "tf_idf_cosine"
        }
    )
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"http://{settings.registry_host}:{settings.registry_port}/register",
                json=registration.model_dump(),
                timeout=30.0
            )
            if response.status_code == 200:
                logger.info("Successfully registered with Service Registry")
            else:
                logger.warning(f"Failed to register with Service Registry: {response.status_code}")
    except Exception as e:
        logger.error(f"Error registering with Service Registry: {e}")

async def send_heartbeat():
    """Send periodic heartbeat to Service Registry"""
    while True:
        try:
            async with httpx.AsyncClient() as client:
                await client.post(
                    f"http://{settings.registry_host}:{settings.registry_port}/heartbeat",
                    json={"service_id": f"rag-context-{settings.service_port}"},
                    timeout=10.0
                )
        except Exception as e:
            logger.warning(f"Heartbeat failed: {e}")
        
        await asyncio.sleep(30)  # Send heartbeat every 30 seconds

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan management"""
    # Startup
    logger.info("Starting RAG Context Service...")
    await register_with_service_registry()
    
    # Start heartbeat task
    heartbeat_task = asyncio.create_task(send_heartbeat())
    
    yield
    
    # Shutdown
    logger.info("Shutting down RAG Context Service...")
    heartbeat_task.cancel()
    try:
        await heartbeat_task
    except asyncio.CancelledError:
        pass

# FastAPI application
app = FastAPI(
    title="RAG Context Service",
    description="MCP RAG Context for indexing and search",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/index", response_model=IndexDataResponse)
async def index_data_endpoint(request: IndexDataRequest):
    """Index data for retrieval"""
    return await rag_service.index_data(request)

@app.post("/search")
async def search_data_endpoint(request: SearchDataRequest):
    """Search indexed data"""
    return await rag_service.search_data(request)

@app.get("/documents/{document_id}")
async def get_document(document_id: str):
    """Get specific document by ID"""
    doc = rag_service.document_store.get_document(document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc

@app.get("/documents")
async def list_documents(
    data_type: Optional[str] = Query(None, description="Filter by data type"),
    limit: int = Query(50, description="Maximum documents to return")
):
    """List all indexed documents"""
    all_docs = rag_service.document_store.documents
    
    # Apply filters
    filtered_docs = {}
    for doc_id, doc in all_docs.items():
        if data_type and doc["metadata"].data_type.value != data_type:
            continue
        filtered_docs[doc_id] = {
            "document_id": doc_id,
            "data_type": doc["metadata"].data_type.value,
            "source": doc["metadata"].source,
            "indexed_at": doc["indexed_at"]
        }
        
        if len(filtered_docs) >= limit:
            break
    
    return {
        "documents": list(filtered_docs.values()),
        "total_documents": len(all_docs),
        "filtered_count": len(filtered_docs)
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "rag-context",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0"
    }

@app.get("/status")
async def get_status():
    """Get service status and statistics"""
    stats = rag_service.document_store.get_stats()
    total_requests = len(rag_service.request_history)
    completed = sum(1 for h in rag_service.request_history.values() 
                   if h.get("status") == ProcessingStatus.COMPLETED)
    failed = sum(1 for h in rag_service.request_history.values() 
                if h.get("status") == ProcessingStatus.FAILED)
    
    return {
        "service": "rag-context",
        "status": ServiceStatus.HEALTHY,
        "statistics": {
            "total_requests": total_requests,
            "completed_requests": completed,
            "failed_requests": failed,
            "success_rate": completed / total_requests if total_requests > 0 else 0,
            "indexed_documents": stats["total_documents"],
            "vector_dimensions": 1000,
            "last_indexed": stats["last_indexed"]
        },
        "supported_data_types": [dt.value for dt in BusinessDataType],
        "uptime": datetime.now().isoformat(),
        "memory_usage": len(str(rag_service.document_store.documents))
    }

@app.get("/history/{request_id}")
async def get_request_history(request_id: str):
    """Get processing history for a specific request"""
    if request_id not in rag_service.request_history:
        raise HTTPException(status_code=404, detail="Request ID not found")
    
    return rag_service.request_history[request_id]

@app.get("/history")
async def get_all_request_history():
    """Get all request processing history"""
    return {
        "total_requests": len(rag_service.request_history),
        "history": rag_service.request_history
    }

if __name__ == "__main__":
    import uvicorn
    
    logger.info(f"Starting RAG Context Service on {settings.service_host}:{settings.service_port}")
    uvicorn.run(
        app,
        host=settings.service_host,
        port=settings.service_port,
        log_level="info"
    )
