"""
Tool Router Agent - Level 2 of Hierarchical Routing
Routes user queries to specific tools within a selected category.

Can also work standalone (without category) for backward compatibility.

Hierarchical Flow:
    Level 1 (Category Router) → Selects "Invoicing"
    Level 2 (Tool Router) → Searches only within "Invoicing" category
"""
import dspy
from typing import List, Dict, Any, Tuple, Optional
from src.tools.registry import ToolRegistry
from src.utils.logger import get_logger

logger = get_logger(__name__)


# DSPy Signature for Router
class ToolRouterSignature(dspy.Signature):
    """Analyze user query and select the most relevant tool category."""
    
    query = dspy.InputField(desc="User's natural language query")
    available_categories = dspy.InputField(desc="List of available tool categories")
    conversation_context = dspy.InputField(desc="Recent conversation history")
    
    selected_category = dspy.OutputField(desc="Most relevant category for this query")
    confidence = dspy.OutputField(desc="Confidence score between 0 and 1")
    reasoning = dspy.OutputField(desc="Brief explanation of why this category was chosen")


class RouterAgent:
    """
    Level 2 Hierarchical Router - Selects specific tool within a category.
    
    Can work in two modes:
    1. Hierarchical (category provided): Search only within that category
    2. Standalone (no category): Search all tools (backward compatible)
    
    Hierarchical mode is the KEY to scalability:
        - Category Router (Level 1) picks 1 of 8 categories
        - Tool Router (Level 2) searches only ~5-10 tools in that category
        - LLM never sees more than 10 options
    """
    
    def __init__(self, tool_registry: ToolRegistry, llm: dspy.LM):
        """
        Initialize the tool router agent.
        
        Args:
            tool_registry: ToolRegistry instance for semantic search
            llm: DSPy LM instance
        """
        self.tool_registry = tool_registry
        self.llm = llm
        
        # Configure DSPy to use our LLM
        dspy.settings.configure(lm=self.llm)
        
        # Create DSPy module for routing
        self.router_module = dspy.ChainOfThought(ToolRouterSignature)
        
        logger.info("tool_router_agent_initialized")
    
    def route(
        self,
        query: str,
        conversation_context: str = "",
        category_filter: Optional[str] = None,
        top_k: int = 10
    ) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        """
        Route a user query to relevant tools.
        
        Args:
            query: User's natural language query
            conversation_context: Recent conversation history
            category_filter: Optional category to filter tools by (for hierarchical routing)
            top_k: Number of tools to retrieve from semantic search
        
        Returns:
            Tuple of (list of relevant tools, routing metadata)
        """
        try:
            if category_filter:
                logger.info("hierarchical_tool_routing", 
                           query=query[:100], 
                           category=category_filter)
            else:
                logger.info("standalone_tool_routing", query=query[:100])
            
            # Stage 1: Semantic search to narrow down candidates
            candidate_tools = self.tool_registry.search_tools(
                query=query,
                limit=top_k,
                score_threshold=0.3,  # Fairly permissive at this stage
                category=category_filter  # Filter by category if provided
            )
            
            if not candidate_tools:
                logger.warning("no_tools_found_in_semantic_search")
                return [], {
                    "stage": "semantic_search",
                    "confidence": 0.0,
                    "reasoning": "No relevant tools found"
                }
            
            # Extract unique categories from candidates
            categories = list(set([tool["category"] for tool in candidate_tools]))
            
            # Stage 2: LLM-based category selection (if multiple categories)
            if len(categories) > 1:
                result = self.router_module(
                    query=query,
                    available_categories=", ".join(categories),
                    conversation_context=conversation_context or "No prior context"
                )
                
                selected_category = result.selected_category
                try:
                    confidence = float(result.confidence)
                except (ValueError, TypeError):
                    confidence = 0.7  # Default if parsing fails
                
                reasoning = result.reasoning
                
                logger.info(
                    "llm_category_selected",
                    category=selected_category,
                    confidence=confidence
                )
            else:
                # Only one category, use it directly
                selected_category = categories[0]
                confidence = 0.9
                reasoning = f"Only category available from semantic search: {selected_category}"
            
            # Filter tools by selected category
            relevant_tools = [
                tool for tool in candidate_tools
                if tool["category"] == selected_category
            ]
            
            # Sort by semantic similarity score
            relevant_tools.sort(key=lambda x: x.get("score", 0), reverse=True)
            
            # Limit to top 5 tools for the next stage
            relevant_tools = relevant_tools[:5]
            
            metadata = {
                "stage": "llm_selection",
                "selected_category": selected_category,
                "confidence": confidence,
                "reasoning": reasoning,
                "candidates_evaluated": len(candidate_tools),
                "tools_selected": len(relevant_tools),
                "hierarchical_mode": category_filter is not None,
                "category_filter": category_filter
            }
            
            logger.info(
                "tool_routing_completed",
                tools_found=len(relevant_tools),
                category=selected_category,
                hierarchical=category_filter is not None
            )
            
            return relevant_tools, metadata
        
        except Exception as e:
            logger.error("routing_error", error=str(e))
            return [], {
                "stage": "error",
                "confidence": 0.0,
                "reasoning": f"Error during routing: {str(e)}"
            }

