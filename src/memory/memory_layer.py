"""
Custom Mem0-inspired Memory Layer
Implements short-term and long-term memory for the agent.
"""
from typing import List, Dict, Any, Optional
from datetime import datetime
from collections import deque

from src.memory.long_term import LongTermMemory
from src.utils.logger import get_logger

logger = get_logger(__name__)


class MemoryLayer:
    """
    Multi-tier memory system for agents.
    - Short-term: Last N conversation turns (in-memory)
    - Long-term: Semantic memory in Qdrant
    """
    
    def __init__(self, user_id: str, short_term_capacity: int = 5):
        """
        Initialize memory layer for a user.
        
        Args:
            user_id: Unique user identifier
            short_term_capacity: Number of recent messages to keep in short-term memory
        """
        self.user_id = user_id
        self.short_term_capacity = short_term_capacity
        
        # Short-term memory: Recent conversation turns
        self.short_term: deque = deque(maxlen=short_term_capacity)
        
        # Long-term memory: Persistent semantic memory
        self.long_term = LongTermMemory(user_id)
        
        logger.info("memory_layer_initialized", user_id=user_id)
    
    def add_interaction(
        self,
        user_message: str,
        assistant_message: str,
        metadata: Optional[Dict[str, Any]] = None
    ):
        """
        Add a conversation interaction to memory.
        
        Args:
            user_message: User's message
            assistant_message: Assistant's response
            metadata: Optional metadata (tools used, execution time, etc.)
        """
        timestamp = datetime.utcnow().isoformat()
        
        # Add to short-term memory
        interaction = {
            "timestamp": timestamp,
            "user_message": user_message,
            "assistant_message": assistant_message,
            "metadata": metadata or {}
        }
        self.short_term.append(interaction)
        
        # Add to long-term memory (asynchronously would be better in production)
        self.long_term.store_interaction(
            user_message=user_message,
            assistant_message=assistant_message,
            timestamp=timestamp,
            metadata=metadata
        )
        
        logger.info(
            "interaction_added_to_memory",
            user_id=self.user_id,
            short_term_size=len(self.short_term)
        )
    
    def get_short_term_context(self) -> str:
        """
        Get recent conversation history as formatted text.
        
        Returns:
            Formatted conversation history
        """
        if not self.short_term:
            return "No recent conversation history."
        
        context_parts = []
        for interaction in self.short_term:
            context_parts.append(f"User: {interaction['user_message']}")
            context_parts.append(f"Assistant: {interaction['assistant_message']}")
        
        return "\n".join(context_parts)
    
    def get_relevant_long_term_context(self, query: str, limit: int = 3) -> str:
        """
        Retrieve relevant past interactions from long-term memory.
        
        Args:
            query: Current user query
            limit: Maximum number of memories to retrieve
        
        Returns:
            Formatted relevant memory context
        """
        memories = self.long_term.search_similar_interactions(query, limit=limit)
        
        if not memories:
            return "No relevant past interactions found."
        
        context_parts = ["Relevant past interactions:"]
        for i, memory in enumerate(memories, 1):
            context_parts.append(
                f"{i}. [{memory.get('timestamp', 'unknown')}] "
                f"User asked: {memory.get('user_message', 'N/A')[:100]}..."
            )
        
        return "\n".join(context_parts)
    
    def get_combined_context(self, current_query: str) -> Dict[str, str]:
        """
        Get both short-term and relevant long-term context.
        
        Args:
            current_query: Current user query
        
        Returns:
            Dictionary with short_term and long_term context
        """
        return {
            "short_term": self.get_short_term_context(),
            "long_term": self.get_relevant_long_term_context(current_query)
        }
    
    def clear_short_term(self):
        """Clear short-term memory (e.g., at session end)."""
        self.short_term.clear()
        logger.info("short_term_memory_cleared", user_id=self.user_id)

