"""
NAJA Phase 5.2: Document Vectorization with Hugging Face Embeddings
=================================================================

This module handles the vectorization of context base documents using
Hugging Face sentence transformers for semantic search capabilities.
"""

import os
import json
import logging
from pathlib import Path
from typing import List, Dict, Any, Tuple
from dataclasses import dataclass
import hashlib

import torch
from sentence_transformers import SentenceTransformer
import numpy as np

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class DocumentChunk:
    """Represents a chunk of document with metadata"""
    content: str
    source_file: str
    chunk_id: str
    chunk_index: int
    embedding: np.ndarray = None
    metadata: Dict[str, Any] = None

class DocumentVectorizer:
    """
    Handles document processing and vectorization using Hugging Face embeddings
    """
    
    def __init__(self, 
                 model_name: str = "paraphrase-MiniLM-L6-v2",
                 chunk_size: int = 512,
                 chunk_overlap: int = 50,
                 device: str = "auto"):
        """
        Initialize the vectorizer
        
        Args:
            model_name: Hugging Face model for embeddings
            chunk_size: Maximum tokens per chunk
            chunk_overlap: Overlap between chunks in tokens
            device: Device to use ('auto', 'cuda', 'cpu')
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        
        # Setup device
        if device == "auto":
            self.device = "cuda" if torch.cuda.is_available() else "cpu"
        else:
            self.device = device
            
        logger.info(f"🚀 Initializing Document Vectorizer...")
        logger.info(f"📦 Model: {model_name}")
        logger.info(f"🎯 Device: {self.device}")
        logger.info(f"📏 Chunk size: {chunk_size} tokens, overlap: {chunk_overlap}")
        
        # Load sentence transformer model
        try:
            self.model = SentenceTransformer(model_name, device=self.device)
            # Use the model's tokenizer directly
            self.tokenizer = self.model.tokenizer
            logger.info(f"✅ Model loaded successfully on {self.device}")
        except Exception as e:
            logger.error(f"❌ Failed to load model: {e}")
            raise
            
        # Memory management for GPU
        if self.device == "cuda":
            torch.cuda.empty_cache()
            total_memory = torch.cuda.get_device_properties(0).total_memory / 1e9
            logger.info(f"💾 GPU Memory: {total_memory:.1f}GB total")
    
    def _create_chunk_id(self, content: str, source_file: str, chunk_index: int) -> str:
        """Create unique chunk ID"""
        content_hash = hashlib.md5(content.encode()).hexdigest()[:8]
        file_name = Path(source_file).stem
        return f"{file_name}_{chunk_index}_{content_hash}"
    
    def _smart_chunk_text(self, text: str, source_file: str) -> List[str]:
        """
        Intelligently chunk text preserving semantic boundaries
        """
        # Split by paragraphs first
        paragraphs = [p.strip() for p in text.split('\n\n') if p.strip()]
        
        chunks = []
        current_chunk = ""
        
        for paragraph in paragraphs:
            # Tokenize to check length
            tokens = self.tokenizer.encode(paragraph, add_special_tokens=False)
            current_tokens = self.tokenizer.encode(current_chunk, add_special_tokens=False)
            
            # If adding this paragraph would exceed chunk size
            if len(current_tokens) + len(tokens) > self.chunk_size:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                    
                # If paragraph itself is too long, split by sentences
                if len(tokens) > self.chunk_size:
                    sentences = [s.strip() for s in paragraph.split('.') if s.strip()]
                    current_chunk = ""
                    
                    for sentence in sentences:
                        sentence_tokens = self.tokenizer.encode(sentence, add_special_tokens=False)
                        current_sentence_tokens = self.tokenizer.encode(current_chunk, add_special_tokens=False)
                        
                        if len(current_sentence_tokens) + len(sentence_tokens) > self.chunk_size:
                            if current_chunk:
                                chunks.append(current_chunk.strip())
                            current_chunk = sentence + "."
                        else:
                            current_chunk += " " + sentence + "." if current_chunk else sentence + "."
                else:
                    current_chunk = paragraph
            else:
                current_chunk += "\n\n" + paragraph if current_chunk else paragraph
        
        # Add final chunk
        if current_chunk:
            chunks.append(current_chunk.strip())
        
        logger.info(f"📄 {Path(source_file).name}: {len(paragraphs)} paragraphs → {len(chunks)} chunks")
        return chunks
    
    def process_document(self, file_path: str) -> List[DocumentChunk]:
        """
        Process a single document into chunks with embeddings
        """
        logger.info(f"📝 Processing: {Path(file_path).name}")
        
        try:
            # Read document
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Create chunks
            chunk_texts = self._smart_chunk_text(content, file_path)
            
            # Generate embeddings for all chunks at once (more efficient)
            logger.info(f"🔢 Generating embeddings for {len(chunk_texts)} chunks...")
            embeddings = self.model.encode(
                chunk_texts, 
                convert_to_tensor=False,
                show_progress_bar=True,
                batch_size=8  # Adjust based on GPU memory
            )
            
            # Create DocumentChunk objects
            chunks = []
            for i, (chunk_text, embedding) in enumerate(zip(chunk_texts, embeddings)):
                chunk_id = self._create_chunk_id(chunk_text, file_path, i)
                
                # Extract metadata from file path and content
                metadata = {
                    "file_type": Path(file_path).suffix,
                    "directory": Path(file_path).parent.name,
                    "tokens": len(self.tokenizer.encode(chunk_text, add_special_tokens=False)),
                    "char_count": len(chunk_text),
                    "has_metrics": any(keyword in chunk_text.lower() 
                                     for keyword in ['revenue', 'ebitda', 'churn', 'cac', '%', '$']),
                    "is_example": 'example' in chunk_text.lower(),
                    "is_guideline": any(keyword in chunk_text.lower() 
                                      for keyword in ['guideline', 'best practice', 'should', 'recommend'])
                }
                
                chunk = DocumentChunk(
                    content=chunk_text,
                    source_file=file_path,
                    chunk_id=chunk_id,
                    chunk_index=i,
                    embedding=embedding,
                    metadata=metadata
                )
                chunks.append(chunk)
            
            logger.info(f"✅ Processed {len(chunks)} chunks from {Path(file_path).name}")
            return chunks
            
        except Exception as e:
            logger.error(f"❌ Error processing {file_path}: {e}")
            return []
    
    def process_context_base(self, context_base_path: str) -> List[DocumentChunk]:
        """
        Process all documents in the context base directory
        """
        context_path = Path(context_base_path)
        logger.info(f"🗂️  Processing context base: {context_path}")
        
        # Find all markdown files
        md_files = list(context_path.rglob("*.md"))
        logger.info(f"📚 Found {len(md_files)} markdown files")
        
        all_chunks = []
        
        for file_path in md_files:
            if file_path.name != "README.md":  # Skip README files
                chunks = self.process_document(str(file_path))
                all_chunks.extend(chunks)
        
        logger.info(f"🎯 Total chunks created: {len(all_chunks)}")
        logger.info(f"📊 Average embedding dimension: {all_chunks[0].embedding.shape[0] if all_chunks else 'N/A'}")
        
        return all_chunks
    
    def save_embeddings(self, chunks: List[DocumentChunk], output_path: str):
        """
        Save embeddings and metadata to disk
        """
        output_path = Path(output_path)
        output_path.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"💾 Saving embeddings to: {output_path}")
        
        # Prepare data for saving
        embeddings_data = {
            "chunks": [],
            "embeddings": [],
            "metadata": {
                "model_name": self.model.get_sentence_embedding_dimension(),
                "chunk_count": len(chunks),
                "embedding_dimension": chunks[0].embedding.shape[0] if chunks else 0,
                "device": self.device
            }
        }
        
        for chunk in chunks:
            embeddings_data["chunks"].append({
                "chunk_id": chunk.chunk_id,
                "content": chunk.content,
                "source_file": chunk.source_file,
                "chunk_index": chunk.chunk_index,
                "metadata": chunk.metadata
            })
            embeddings_data["embeddings"].append(chunk.embedding.tolist())
        
        # Save chunks and embeddings
        with open(output_path / "chunks.json", 'w', encoding='utf-8') as f:
            json.dump({k: v for k, v in embeddings_data.items() if k != "embeddings"}, f, indent=2, ensure_ascii=False)
        
        # Save embeddings as numpy array
        embeddings_array = np.array([chunk.embedding for chunk in chunks])
        np.save(output_path / "embeddings.npy", embeddings_array)
        
        logger.info(f"✅ Saved {len(chunks)} chunks and embeddings")
        logger.info(f"📄 Chunks metadata: {output_path / 'chunks.json'}")
        logger.info(f"🔢 Embeddings array: {output_path / 'embeddings.npy'}")
    
    def cleanup_gpu_memory(self):
        """Clean up GPU memory"""
        if self.device == "cuda":
            torch.cuda.empty_cache()
            logger.info("🧹 GPU memory cleaned")

def main():
    """Main function for testing vectorization"""
    # Initialize vectorizer
    vectorizer = DocumentVectorizer(
        model_name="all-MiniLM-L6-v2",
        chunk_size=512,
        chunk_overlap=50
    )
    
    # Process context base
    context_base_path = "context_base"
    chunks = vectorizer.process_context_base(context_base_path)
    
    # Save embeddings
    output_path = "context_base/embeddings"
    vectorizer.save_embeddings(chunks, output_path)
    
    # Cleanup
    vectorizer.cleanup_gpu_memory()
    
    logger.info("🎉 Vectorization complete!")

if __name__ == "__main__":
    main()
