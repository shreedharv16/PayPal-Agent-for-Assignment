"""
Initialize Qdrant Collections
Creates all necessary collections for the PayPal Agent system.
"""
import sys
import os

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PayloadSchemaType

from src.config import settings
from src.utils.logger import get_logger

logger = get_logger(__name__)


def init_qdrant(force_recreate=False):
    """Initialize all Qdrant collections.
    
    Args:
        force_recreate: If True, delete existing collections and recreate them
    """
    try:
        logger.info("initializing_qdrant_collections")
        
        # Connect to Qdrant
        client = QdrantClient(
            url=settings.qdrant_url,
            api_key=settings.qdrant_api_key,
        )
        
        # Test connection
        collections = client.get_collections()
        logger.info("connected_to_qdrant", existing_collections=len(collections.collections))
        
        # Collections to create
        collections_config = [
            {
                "name": settings.tool_registry_collection,
                "description": "Tool registry for PayPal APIs"
            },
            {
                "name": settings.memory_collection,
                "description": "Long-term memory for user interactions"
            },
            {
                "name": settings.docs_collection,
                "description": "PayPal documentation for RAG"
            }
        ]
        
        # Create collections
        for config in collections_config:
            collection_name = config["name"]
            
            # Check if exists
            existing = [c.name for c in collections.collections]
            if collection_name in existing:
                if force_recreate:
                    logger.info("deleting_existing_collection", collection=collection_name)
                    print(f"  - Deleting existing collection: {collection_name}")
                    client.delete_collection(collection_name=collection_name)
                else:
                    logger.info("collection_already_exists", collection=collection_name)
                    print(f"  - Collection already exists: {collection_name} (use --force to recreate)")
                    continue
            
            # Create collection
            print(f"  - Creating collection: {collection_name} (dimension: {settings.vector_dimension})")
            client.create_collection(
                collection_name=collection_name,
                vectors_config=VectorParams(
                    size=settings.vector_dimension,
                    distance=Distance.COSINE
                )
            )
            
            # Create payload indexes
            if collection_name == settings.memory_collection:
                print(f"    - Creating index for user_id field...")
                client.create_payload_index(
                    collection_name=collection_name,
                    field_name="user_id",
                    field_schema=PayloadSchemaType.KEYWORD
                )
                logger.info("payload_index_created", collection=collection_name, field="user_id")
            
            # Create category index for tool registry (for hierarchical filtering)
            if collection_name == settings.tool_registry_collection:
                print(f"    - Creating index for category field...")
                client.create_payload_index(
                    collection_name=collection_name,
                    field_name="category",
                    field_schema=PayloadSchemaType.KEYWORD
                )
                logger.info("payload_index_created", collection=collection_name, field="category")
            
            logger.info("collection_created", collection=collection_name, dimension=settings.vector_dimension)
        
        logger.info("qdrant_initialization_completed")
        print(f"\n[OK] Qdrant collections initialized successfully!")
        print(f"  Vector dimension: {settings.vector_dimension}")
        print(f"  LLM Provider: {settings.llm_provider}")
        
    except Exception as e:
        logger.error("qdrant_initialization_failed", error=str(e))
        print(f"[ERROR] Failed to initialize Qdrant: {e}")
        sys.exit(1)


if __name__ == "__main__":
    import argparse
    
    # Set UTF-8 encoding for Windows console
    if sys.platform == 'win32':
        try:
            import io
            sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
        except:
            pass  # If it fails, continue without UTF-8
    
    parser = argparse.ArgumentParser(description="Initialize Qdrant collections")
    parser.add_argument("--force", action="store_true", help="Force recreate existing collections")
    args = parser.parse_args()
    
    print("=" * 60)
    print("QDRANT INITIALIZATION")
    print("=" * 60)
    print(f"\nConfiguration:")
    print(f"  LLM Provider: {settings.llm_provider}")
    print(f"  Vector Dimension: {settings.vector_dimension}")
    print(f"  Qdrant URL: {settings.qdrant_url}")
    
    if args.force:
        print(f"\n[!] Force recreate mode enabled - existing collections will be deleted!")
    
    print("\nInitializing collections...\n")
    init_qdrant(force_recreate=args.force)

