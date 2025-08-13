"""
NAJA RAG Maintenance CLI
=========================

One-shot utilities to:
- Rebuild local embeddings from the context base
- Recreate Weaviate schema and reindex from saved embeddings

Usage examples:
  python scripts/rag_maintenance.py --action rebuild-embeddings
  python scripts/rag_maintenance.py --action reindex-weaviate
  python scripts/rag_maintenance.py --action all
"""

import argparse
import logging
import sys
from pathlib import Path

# Ensure repo root on path when executed directly
CURRENT_FILE = Path(__file__).resolve()
REPO_ROOT = CURRENT_FILE.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.rag.document_vectorizer import DocumentVectorizer
from src.rag.weaviate_v3_indexer import WeaviateV3Indexer


logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger("rag_maintenance")


def rebuild_embeddings(context_base: Path, embeddings_path: Path, model_name: str, chunk_size: int, chunk_overlap: int) -> bool:
    logger.info("🚧 Rebuilding embeddings")
    logger.info(f"📂 Context base: {context_base}")
    logger.info(f"💾 Output path:   {embeddings_path}")
    try:
        vec = DocumentVectorizer(model_name=model_name, chunk_size=chunk_size, chunk_overlap=chunk_overlap)
        chunks = vec.process_context_base(str(context_base))
        embeddings_path.mkdir(parents=True, exist_ok=True)
        vec.save_embeddings(chunks, str(embeddings_path))
        vec.cleanup_gpu_memory()
        logger.info("✅ Embeddings rebuilt successfully")
        return True
    except Exception as e:
        logger.error(f"❌ Failed to rebuild embeddings: {e}")
        return False


def reindex_weaviate(embeddings_path: Path, host: str, port: int) -> bool:
    logger.info("🚧 Reindexing Weaviate from local embeddings")
    logger.info(f"🌐 Weaviate: http://{host}:{port}")
    try:
        indexer = WeaviateV3Indexer(host=host, port=port)
        if not indexer.connect():
            return False
        if not indexer.create_schema():
            return False

        chunks_file = embeddings_path / "chunks.json"
        emb_file = embeddings_path / "embeddings.npy"
        if not chunks_file.exists() or not emb_file.exists():
            logger.error(f"❌ Missing embeddings artifacts in {embeddings_path}")
            return False

        if not indexer.index_documents(str(chunks_file), str(emb_file)):
            return False

        indexer.get_stats()
        indexer.close()
        logger.info("✅ Weaviate reindexed successfully")
        return True
    except Exception as e:
        logger.error(f"❌ Failed to reindex Weaviate: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(description="NAJA RAG Maintenance CLI")
    parser.add_argument("--action", choices=["rebuild-embeddings", "reindex-weaviate", "all"], default="all")
    parser.add_argument("--context-base", default=str(Path("context_base")), help="Path to the context base directory")
    parser.add_argument("--embeddings-path", default=str(Path("context_base") / "embeddings"), help="Where to write/read embeddings")
    parser.add_argument("--model-name", default="paraphrase-MiniLM-L6-v2", help="SentenceTransformer model name")
    parser.add_argument("--chunk-size", type=int, default=512)
    parser.add_argument("--chunk-overlap", type=int, default=50)
    parser.add_argument("--weaviate-host", default="localhost")
    parser.add_argument("--weaviate-port", type=int, default=8080)

    args = parser.parse_args()

    context_base = Path(args.context_base)
    embeddings_path = Path(args.embeddings_path)

    ok = True
    if args.action in ("rebuild-embeddings", "all"):
        ok = ok and rebuild_embeddings(context_base, embeddings_path, args.model_name, args.chunk_size, args.chunk_overlap)

    if args.action in ("reindex-weaviate", "all"):
        ok = ok and reindex_weaviate(embeddings_path, args.weaviate_host, args.weaviate_port)

    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
