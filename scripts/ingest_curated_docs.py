"""
Ingest curated documentation into Qdrant for RAG.
Loads docs from curated_docs.json, generates embeddings, and stores in Qdrant.
"""
import json
import sys
import io
from pathlib import Path

# Fix Windows console encoding
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.config import settings
from src.llm.embeddings import get_embedding_provider
from qdrant_client import QdrantClient
from qdrant_client.models import PointStruct, Distance, VectorParams
import structlog

logger = structlog.get_logger()


def init_qdrant_collection():
    """Initialize or recreate the paypal_docs collection."""
    client = QdrantClient(url=settings.qdrant_url, api_key=settings.qdrant_api_key or None)
    
    collection_name = settings.docs_collection
    
    # Check if collection exists
    collections = client.get_collections().collections
    exists = any(c.name == collection_name for c in collections)
    
    if exists:
        print(f"  Collection '{collection_name}' already exists. Deleting...")
        client.delete_collection(collection_name)
    
    print(f"  Creating collection '{collection_name}' with dimension {settings.vector_dimension}...")
    client.create_collection(
        collection_name=collection_name,
        vectors_config=VectorParams(
            size=settings.vector_dimension,
            distance=Distance.COSINE
        )
    )
    
    logger.info("qdrant_collection_created", collection=collection_name)
    return client


def load_curated_docs():
    """Load curated docs from JSON file."""
    docs_file = project_root / "docs" / "curated_docs.json"
    
    if not docs_file.exists():
        raise FileNotFoundError(f"Curated docs not found at: {docs_file}")
    
    print(f"  Loading docs from: {docs_file}")
    with open(docs_file, 'r', encoding='utf-8') as f:
        docs = json.load(f)
    
    print(f"  Loaded {len(docs)} documents")
    logger.info("docs_loaded", count=len(docs))
    return docs


def generate_embeddings(docs, embedding_provider):
    """Generate embeddings for all documents."""
    print(f"\n  Generating embeddings for {len(docs)} documents...")
    
    embeddings = []
    for i, doc in enumerate(docs, 1):
        # Combine question and answer for better semantic search
        text = f"{doc['question']}\n\n{doc['answer']}"
        
        print(f"    [{i}/{len(docs)}] Generating embedding for: {doc['id']}")
        
        try:
            embedding = embedding_provider.embed_text(text)
            embeddings.append(embedding)
            logger.info("embedding_generated", doc_id=doc['id'])
        except Exception as e:
            logger.error("embedding_failed", doc_id=doc['id'], error=str(e))
            print(f"      ERROR: {e}")
            # Use zero vector as fallback
            embeddings.append([0.0] * settings.vector_dimension)
    
    print(f"  Generated {len(embeddings)} embeddings")
    return embeddings


def ingest_to_qdrant(client, docs, embeddings):
    """Store docs with embeddings in Qdrant."""
    collection_name = settings.docs_collection
    
    print(f"\n  Uploading {len(docs)} documents to Qdrant...")
    
    points = []
    for idx, (doc, embedding) in enumerate(zip(docs, embeddings), 1):
        # Qdrant requires integer or UUID IDs, use integer
        point = PointStruct(
            id=idx,  # Use integer ID
            vector=embedding,
            payload={
                "doc_id": doc['id'],  # Store original doc_id in payload
                "category": doc['category'],
                "question": doc['question'],
                "answer": doc['answer'],
                "keywords": doc['keywords'],
                "source": doc['source'],
                "related_tools": doc.get('related_tools', [])
            }
        )
        points.append(point)
    
    # Upload in batches
    batch_size = 10
    for i in range(0, len(points), batch_size):
        batch = points[i:i+batch_size]
        client.upsert(
            collection_name=collection_name,
            points=batch
        )
        print(f"    Uploaded batch {i//batch_size + 1}/{(len(points)-1)//batch_size + 1}")
    
    print(f"  Successfully uploaded {len(points)} documents")
    logger.info("docs_ingested", count=len(points))


def verify_ingestion(client):
    """Verify documents were ingested correctly."""
    collection_name = settings.docs_collection
    
    print(f"\n  Verifying ingestion...")
    
    collection_info = client.get_collection(collection_name)
    print(f"    Total vectors in collection: {collection_info.points_count}")
    
    # Test search
    embedding_provider = get_embedding_provider()
    test_query = "How do I create an invoice?"
    query_embedding = embedding_provider.embed_text(test_query)
    
    results = client.search(
        collection_name=collection_name,
        query_vector=query_embedding,
        limit=3
    )
    
    print(f"\n    Test search: '{test_query}'")
    print(f"    Found {len(results)} results:")
    for i, result in enumerate(results, 1):
        print(f"      {i}. {result.payload['question']} (score: {result.score:.3f})")
    
    logger.info("ingestion_verified", total_docs=collection_info.points_count)


def main():
    """Main ingestion pipeline."""
    print("="*80)
    print("INGESTING CURATED DOCUMENTATION INTO QDRANT")
    print("="*80)
    print()
    
    try:
        # Step 1: Initialize Qdrant collection
        print("[1/5] Initializing Qdrant collection...")
        client = init_qdrant_collection()
        print("  Done!")
        
        # Step 2: Load curated docs
        print("\n[2/5] Loading curated documentation...")
        docs = load_curated_docs()
        print("  Done!")
        
        # Step 3: Initialize embedding provider
        print("\n[3/5] Initializing embedding provider...")
        embedding_provider = get_embedding_provider()
        print(f"  Using: {settings.llm_provider}")
        print("  Done!")
        
        # Step 4: Generate embeddings
        print("\n[4/5] Generating embeddings...")
        embeddings = generate_embeddings(docs, embedding_provider)
        print("  Done!")
        
        # Step 5: Ingest to Qdrant
        print("\n[5/5] Ingesting to Qdrant...")
        ingest_to_qdrant(client, docs, embeddings)
        print("  Done!")
        
        # Verify
        verify_ingestion(client)
        
        print()
        print("="*80)
        print("INGESTION COMPLETE!")
        print("="*80)
        print()
        print(f"Successfully ingested {len(docs)} documents into '{settings.docs_collection}'")
        print()
        print("Next steps:")
        print("  1. Update workflow.py to add RAG handler")
        print("  2. Test with queries like: 'How do I create an invoice?'")
        print()
        
    except Exception as e:
        print()
        print("="*80)
        print("INGESTION FAILED!")
        print("="*80)
        print(f"Error: {e}")
        logger.error("ingestion_failed", error=str(e))
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()

