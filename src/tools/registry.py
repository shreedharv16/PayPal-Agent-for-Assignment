"""
Tool Registry with Qdrant vector storage for semantic search.
Central registry for all available tools (PayPal API endpoints).
"""
from typing import List, Optional, Dict, Any
import uuid
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct, Filter, FieldCondition, MatchValue

from src.config import settings
from src.tools.base import ToolDefinition
from src.llm.embeddings import get_embedding_provider
from src.utils.logger import get_logger

logger = get_logger(__name__)


class ToolRegistry:
    """
    Central registry for all tools with semantic search capabilities.
    Uses Qdrant for vector storage and retrieval.
    """
    
    def __init__(self):
        """Initialize the tool registry."""
        self.qdrant_client = QdrantClient(
            url=settings.qdrant_url,
            api_key=settings.qdrant_api_key,
        )
        self.collection_name = settings.tool_registry_collection
        self.embedding_provider = get_embedding_provider()
        self._ensure_collection_exists()
    
    def _ensure_collection_exists(self):
        """Create the collection if it doesn't exist."""
        try:
            collections = self.qdrant_client.get_collections().collections
            if not any(c.name == self.collection_name for c in collections):
                logger.info("creating_tool_registry_collection", collection=self.collection_name)
                self.qdrant_client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=VectorParams(
                        size=settings.vector_dimension,
                        distance=Distance.COSINE
                    )
                )
                logger.info("collection_created", collection=self.collection_name)
            else:
                logger.info("collection_exists", collection=self.collection_name)
        except Exception as e:
            logger.error("error_creating_collection", error=str(e))
            raise
    
    def register_tool(self, tool: ToolDefinition) -> str:
        """
        Register a tool in the registry with semantic embedding.
        
        Args:
            tool: ToolDefinition instance
        
        Returns:
            Tool ID
        """
        try:
            # Generate embedding from tool's search text
            search_text = tool.to_search_text()
            embedding = self.embedding_provider.embed_text(search_text)
            
            # Create point for Qdrant
            point = PointStruct(
                id=str(uuid.uuid4()),  # Use UUID for Qdrant
                vector=embedding,
                payload={
                    "tool_id": tool.tool_id,
                    "name": tool.name,
                    "description": tool.description,
                    "category": tool.category,
                    "subcategory": tool.subcategory,
                    "http_method": tool.http_method,
                    "endpoint": tool.endpoint,
                    "parameters": [p.dict() for p in tool.parameters],
                    "tags": tool.tags,
                    "examples": tool.examples,
                    "requires_auth": tool.requires_auth,
                }
            )
            
            # Upsert to Qdrant
            self.qdrant_client.upsert(
                collection_name=self.collection_name,
                points=[point]
            )
            
            logger.info("tool_registered", tool_id=tool.tool_id, category=tool.category)
            return tool.tool_id
        
        except Exception as e:
            logger.error("error_registering_tool", tool_id=tool.tool_id, error=str(e))
            raise
    
    def search_tools(
        self,
        query: str,
        limit: int = 10,
        category: Optional[str] = None,
        score_threshold: float = 0.5
    ) -> List[Dict[str, Any]]:
        """
        Semantic search for tools based on query.
        
        Args:
            query: Natural language query
            limit: Maximum number of tools to return
            category: Optional category filter
            score_threshold: Minimum similarity score (0-1)
        
        Returns:
            List of tool dictionaries with scores
        """
        try:
            # Generate query embedding
            query_embedding = self.embedding_provider.embed_text(query)
            
            # Prepare filter if category specified
            query_filter = None
            if category:
                query_filter = Filter(
                    must=[
                        FieldCondition(
                            key="category",
                            match=MatchValue(value=category)
                        )
                    ]
                )
            
            # Search Qdrant
            results = self.qdrant_client.search(
                collection_name=self.collection_name,
                query_vector=query_embedding,
                limit=limit,
                score_threshold=score_threshold,
                query_filter=query_filter
            )
            
            # Format results
            tools = []
            for result in results:
                tool_data = result.payload
                tool_data["score"] = result.score
                tools.append(tool_data)
            
            logger.info("tools_searched", query=query, found=len(tools))
            return tools
        
        except Exception as e:
            logger.error("error_searching_tools", error=str(e))
            raise
    
    def get_tool_by_id(self, tool_id: str) -> Optional[Dict[str, Any]]:
        """
        Get a specific tool by its ID.
        
        Args:
            tool_id: Unique tool identifier
        
        Returns:
            Tool dictionary or None if not found
        """
        try:
            # Search by tool_id in payload
            results = self.qdrant_client.scroll(
                collection_name=self.collection_name,
                scroll_filter=Filter(
                    must=[
                        FieldCondition(
                            key="tool_id",
                            match=MatchValue(value=tool_id)
                        )
                    ]
                ),
                limit=1
            )
            
            if results[0]:  # results is a tuple (points, next_page_offset)
                return results[0][0].payload
            return None
        
        except Exception as e:
            logger.error("error_getting_tool", tool_id=tool_id, error=str(e))
            return None
    
    def list_categories(self) -> List[str]:
        """
        Get list of all unique categories.
        
        Returns:
            List of category names
        """
        # For assignment purposes, we can hardcode or query Qdrant
        # In production, you'd want to aggregate from Qdrant
        return [
            "Payments",
            "Invoicing",
            "Orders",
            "Subscriptions",
            "Disputes",
            "Payouts",
            "Webhooks"
        ]
    
    def get_tool_count(self) -> int:
        """Get total number of registered tools."""
        try:
            collection_info = self.qdrant_client.get_collection(self.collection_name)
            return collection_info.points_count
        except Exception as e:
            logger.error("error_getting_tool_count", error=str(e))
            return 0

