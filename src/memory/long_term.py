"""
Long-term memory storage using Qdrant.
Stores conversation interactions semantically for retrieval.
"""
from typing import List, Dict, Any, Optional
import uuid
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct, Filter, FieldCondition, MatchValue

from src.config import settings
from src.llm.embeddings import get_embedding_provider
from src.utils.logger import get_logger

logger = get_logger(__name__)


class LongTermMemory:
    """
    Long-term semantic memory storage in Qdrant.
    Stores past interactions for contextual retrieval.
    """
    
    def __init__(self, user_id: str):
        """
        Initialize long-term memory for a user.
        
        Args:
            user_id: Unique user identifier
        """
        self.user_id = user_id
        self.qdrant_client = QdrantClient(
            url=settings.qdrant_url,
            api_key=settings.qdrant_api_key,
        )
        self.collection_name = settings.memory_collection
        self.embedding_provider = get_embedding_provider()
        self._ensure_collection_exists()
    
    def _ensure_collection_exists(self):
        """Create the memory collection if it doesn't exist."""
        try:
            collections = self.qdrant_client.get_collections().collections
            if not any(c.name == self.collection_name for c in collections):
                logger.info("creating_memory_collection", collection=self.collection_name)
                self.qdrant_client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=VectorParams(
                        size=settings.vector_dimension,
                        distance=Distance.COSINE
                    )
                )
                logger.info("collection_created", collection=self.collection_name)
        except Exception as e:
            logger.error("error_creating_memory_collection", error=str(e))
            # Don't raise - memory is not critical for basic operation
    
    def store_interaction(
        self,
        user_message: str,
        assistant_message: str,
        timestamp: str,
        metadata: Optional[Dict[str, Any]] = None
    ):
        """
        Store a conversation interaction in long-term memory.
        
        Args:
            user_message: User's message
            assistant_message: Assistant's response
            timestamp: ISO timestamp
            metadata: Optional metadata
        """
        try:
            # Create semantic text for embedding (focus on user intent)
            semantic_text = f"User query: {user_message}. Context: {assistant_message[:200]}"
            
            # Generate embedding
            embedding = self.embedding_provider.embed_text(semantic_text)
            
            # Create point
            point = PointStruct(
                id=str(uuid.uuid4()),
                vector=embedding,
                payload={
                    "user_id": self.user_id,
                    "user_message": user_message,
                    "assistant_message": assistant_message,
                    "timestamp": timestamp,
                    "metadata": metadata or {}
                }
            )
            
            # Store in Qdrant
            self.qdrant_client.upsert(
                collection_name=self.collection_name,
                points=[point]
            )
            
            logger.info("interaction_stored_in_long_term", user_id=self.user_id)
        
        except Exception as e:
            logger.error("error_storing_interaction", error=str(e))
            # Don't raise - memory storage failure shouldn't break the system
    
    def search_similar_interactions(
        self,
        query: str,
        limit: int = 3,
        score_threshold: float = 0.6
    ) -> List[Dict[str, Any]]:
        """
        Search for similar past interactions.
        
        Args:
            query: Current user query
            limit: Maximum number of results
            score_threshold: Minimum similarity score
        
        Returns:
            List of similar past interactions
        """
        try:
            # Generate query embedding
            query_embedding = self.embedding_provider.embed_text(query)
            
            # Search with user_id filter
            results = self.qdrant_client.search(
                collection_name=self.collection_name,
                query_vector=query_embedding,
                limit=limit,
                score_threshold=score_threshold,
                query_filter=Filter(
                    must=[
                        FieldCondition(
                            key="user_id",
                            match=MatchValue(value=self.user_id)
                        )
                    ]
                )
            )
            
            # Format results
            memories = []
            for result in results:
                memory = result.payload
                memory["score"] = result.score
                memories.append(memory)
            
            logger.info(
                "memories_retrieved",
                user_id=self.user_id,
                count=len(memories)
            )
            return memories
        
        except Exception as e:
            logger.error("error_searching_memories", error=str(e))
            return []

