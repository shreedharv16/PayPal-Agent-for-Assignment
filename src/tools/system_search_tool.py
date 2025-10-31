"""
System Search Tool for capability discovery and introspection.
Allows users to discover what the agent can do.
"""
from typing import List, Dict, Any
from src.tools.registry import ToolRegistry
from src.utils.logger import get_logger

logger = get_logger(__name__)


class SystemSearchTool:
    """
    Tool for system introspection and capability discovery.
    Helps users understand what the agent can do.
    """
    
    def __init__(self, tool_registry: ToolRegistry):
        """
        Initialize system search tool.
        
        Args:
            tool_registry: ToolRegistry instance
        """
        self.tool_registry = tool_registry
        logger.info("system_search_tool_initialized")
    
    def search_capabilities(self, query: str) -> str:
        """
        Search for agent capabilities matching the query.
        
        Args:
            query: User's search query
        
        Returns:
            Human-readable description of capabilities
        """
        try:
            logger.info("searching_capabilities", query=query)
            
            # Search tools semantically
            tools = self.tool_registry.search_tools(
                query=query,
                limit=5,
                score_threshold=0.3
            )
            
            if not tools:
                return "I couldn't find any capabilities matching your query. Try asking 'What can you do?' for a full list."
            
            # Format response
            response_parts = [f"I can help you with the following {len(tools)} capabilities:"]
            
            for i, tool in enumerate(tools, 1):
                response_parts.append(
                    f"\n{i}. **{tool['name']}** ({tool['category']}): {tool['description'][:100]}..."
                )
            
            return "\n".join(response_parts)
        
        except Exception as e:
            logger.error("capability_search_error", error=str(e))
            return f"Error searching capabilities: {str(e)}"
    
    def list_categories(self) -> str:
        """
        List all available tool categories.
        
        Returns:
            Formatted list of categories
        """
        try:
            categories = self.tool_registry.list_categories()
            
            response = "I can help you with these categories:\n"
            response += "\n".join([f"- {cat}" for cat in categories])
            response += "\n\nAsk me about a specific category to see what I can do!"
            
            return response
        
        except Exception as e:
            logger.error("list_categories_error", error=str(e))
            return "Error listing categories."
    
    def get_tool_details(self, tool_id: str) -> str:
        """
        Get detailed information about a specific tool.
        
        Args:
            tool_id: Tool identifier
        
        Returns:
            Formatted tool details
        """
        try:
            tool = self.tool_registry.get_tool_by_id(tool_id)
            
            if not tool:
                return f"Tool '{tool_id}' not found."
            
            response = f"**{tool['name']}**\n"
            response += f"Category: {tool['category']}\n"
            response += f"Description: {tool['description']}\n"
            response += f"\nParameters:\n"
            
            for param in tool.get('parameters', []):
                required = " (required)" if param['required'] else " (optional)"
                response += f"- {param['name']} ({param['type']}){required}: {param['description']}\n"
            
            return response
        
        except Exception as e:
            logger.error("get_tool_details_error", error=str(e))
            return f"Error getting tool details: {str(e)}"
    
    def get_system_status(self) -> Dict[str, Any]:
        """
        Get system status information.
        
        Returns:
            Dictionary with system status
        """
        try:
            tool_count = self.tool_registry.get_tool_count()
            categories = self.tool_registry.list_categories()
            
            return {
                "status": "operational",
                "total_tools": tool_count,
                "categories": len(categories),
                "category_list": categories
            }
        
        except Exception as e:
            logger.error("get_system_status_error", error=str(e))
            return {
                "status": "error",
                "error": str(e)
            }

