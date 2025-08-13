#!/usr/bin/env python3
"""
NAJA Phase 5.2 Test: Document Vectorization
==========================================

Test script for vectorizing context base documents using Hugging Face embeddings.
"""

import sys
from pathlib import Path

# Add src to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / "src"))

def test_vectorization():
    """Test the document vectorization process"""
    print("🚀 NAJA Phase 5.2: Document Vectorization Test")
    print("=" * 60)
    
    try:
        from src.rag.document_vectorizer import DocumentVectorizer
        
        print("📦 Importing document vectorizer...")
        
        # Initialize vectorizer
        print("🔧 Initializing vectorizer...")
        vectorizer = DocumentVectorizer(
            model_name="all-MiniLM-L6-v2",
            chunk_size=512,
            chunk_overlap=50
        )
        
        # Process context base
        print("📚 Processing context base documents...")
        context_base_path = "context_base"
        chunks = vectorizer.process_context_base(context_base_path)
        
        if chunks:
            print(f"✅ Successfully created {len(chunks)} chunks")
            
            # Show sample chunk info
            sample_chunk = chunks[0]
            print(f"\n📄 Sample chunk:")
            print(f"   ID: {sample_chunk.chunk_id}")
            print(f"   Source: {Path(sample_chunk.source_file).name}")
            print(f"   Tokens: {sample_chunk.metadata.get('tokens', 'N/A')}")
            print(f"   Embedding shape: {sample_chunk.embedding.shape}")
            print(f"   Content preview: {sample_chunk.content[:100]}...")
            
            # Save embeddings
            print("\n💾 Saving embeddings...")
            output_path = "context_base/embeddings"
            vectorizer.save_embeddings(chunks, output_path)
            
            # Show statistics
            print(f"\n📊 Vectorization Statistics:")
            print(f"   Total documents processed: {len(set(chunk.source_file for chunk in chunks))}")
            print(f"   Total chunks created: {len(chunks)}")
            print(f"   Average chunk size: {sum(chunk.metadata.get('tokens', 0) for chunk in chunks) / len(chunks):.1f} tokens")
            print(f"   Embedding dimension: {chunks[0].embedding.shape[0]}")
            
            # Cleanup
            vectorizer.cleanup_gpu_memory()
            
            print("\n🎉 Phase 5.2 Vectorization: SUCCESS!")
            return True
        else:
            print("❌ No chunks created")
            return False
            
    except Exception as e:
        print(f"❌ Error during vectorization: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_vectorization()
    sys.exit(0 if success else 1)
