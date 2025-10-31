"""
FastAPI Application Entry Point
Main application for the PayPal Agent system.
"""
import uuid
from contextlib import asynccontextmanager
from typing import List, Dict, Any
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from src.api.models import (
    ChatRequest,
    ChatResponse,
    SystemStatusResponse,
    ErrorResponse
)
from src.config import settings
from src.tools.registry import ToolRegistry
from src.graph.workflow import AgentWorkflow
from src.tools.rag_tool import RAGTool
from src.tools.system_search_tool import SystemSearchTool
from src.utils.logger import get_logger

logger = get_logger(__name__)

# Global instances (initialized on startup)
tool_registry: ToolRegistry = None
workflow: AgentWorkflow = None
rag_tool: RAGTool = None
system_search: SystemSearchTool = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle manager for FastAPI app."""
    global tool_registry, workflow, rag_tool, system_search
    
    logger.info("application_startup_initiated")
    
    # Initialize components
    try:
        tool_registry = ToolRegistry()
        workflow = AgentWorkflow(tool_registry)
        rag_tool = RAGTool()
        system_search = SystemSearchTool(tool_registry)
        
        logger.info("application_startup_completed")
    except Exception as e:
        logger.error("application_startup_failed", error=str(e))
        raise
    
    yield
    
    # Cleanup on shutdown
    logger.info("application_shutdown")


# Create FastAPI app
app = FastAPI(
    title="PayPal Agent API",
    description="Scalable Agentic System for PayPal API Management",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # For development; restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", tags=["Root"])
async def root():
    """Root endpoint."""
    return {
        "service": "PayPal Agent API",
        "version": "1.0.0",
        "status": "operational"
    }


@app.get("/health", tags=["System"])
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "environment": settings.environment
    }


@app.post("/api/v1/chat", response_model=ChatResponse, tags=["Chat"])
async def chat(request: ChatRequest):
    """
    Main chat endpoint for user interactions.
    
    Processes natural language queries and executes appropriate PayPal API calls.
    """
    try:
        logger.info("chat_request_received", user_id=request.user_id)
        
        # Generate session ID if not provided
        session_id = request.session_id or str(uuid.uuid4())
        
        # Let the workflow handle ALL queries with LLM-based routing
        # The workflow will intelligently route to:
        # - Memory handler for "what did I do?" queries
        # - PayPal tools for action queries  
        # - System search/RAG if needed
        
        # Run through main workflow
        result = workflow.run(
            user_query=request.message,
            user_id=request.user_id,
            session_id=session_id
        )
        
        return ChatResponse(
            response=result["response"],
            success=result["success"],
            metadata=result["metadata"],
            session_id=result["session_id"]
        )
    
    except Exception as e:
        logger.error("chat_request_failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/system/status", response_model=SystemStatusResponse, tags=["System"])
async def system_status():
    """Get system status and statistics."""
    try:
        status = system_search.get_system_status()
        return SystemStatusResponse(**status)
    except Exception as e:
        logger.error("system_status_failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/system/categories", tags=["System"])
async def list_categories():
    """List all available tool categories."""
    try:
        categories = tool_registry.list_categories()
        return {
            "categories": categories,
            "count": len(categories)
        }
    except Exception as e:
        logger.error("list_categories_failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/system/tools/search", tags=["System"])
async def search_tools(q: str, limit: int = 5):
    """
    Search for tools by natural language query.
    
    Args:
        q: Search query
        limit: Maximum number of results
    """
    try:
        tools = tool_registry.search_tools(query=q, limit=limit)
        return {
            "query": q,
            "results": tools,
            "count": len(tools)
        }
    except Exception as e:
        logger.error("search_tools_failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/system/tools/{tool_id}", tags=["System"])
async def get_tool(tool_id: str):
    """Get detailed information about a specific tool."""
    try:
        tool = tool_registry.get_tool_by_id(tool_id)
        if not tool:
            raise HTTPException(status_code=404, detail=f"Tool {tool_id} not found")
        return tool
    except HTTPException:
        raise
    except Exception as e:
        logger.error("get_tool_failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/docs/search", tags=["Documentation"])
async def search_docs(q: str):
    """
    Search PayPal API documentation.
    
    Args:
        q: Documentation query
    """
    try:
        answer = rag_tool.query(q)
        return {
            "query": q,
            "answer": answer
        }
    except Exception as e:
        logger.error("search_docs_failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/system/reset-paypal-client", tags=["System"])
async def reset_paypal_client_endpoint():
    """
    Force reset the PayPal client singleton.
    Useful when credentials have changed and need to be reloaded.
    """
    try:
        from src.utils.paypal_client import reset_paypal_client as reset_client, get_paypal_client
        
        # Reset the singleton
        reset_client()
        
        # Create new client with current settings
        client = get_paypal_client(force_recreate=True)
        
        return {
            "status": "success",
            "message": "PayPal client has been reset and recreated",
            "using_custom_credentials": bool(settings.paypal_client_id),
            "client_id_prefix": settings.paypal_client_id[:15] if settings.paypal_client_id else "default",
            "mode": settings.paypal_mode
        }
    except Exception as e:
        logger.error("reset_paypal_client_failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/system/debug/paypal-config", tags=["System"])
async def get_paypal_config():
    """
    Debug endpoint to check current PayPal configuration.
    """
    return {
        "has_client_id": bool(settings.paypal_client_id),
        "has_client_secret": bool(settings.paypal_client_secret),
        "client_id_prefix": settings.paypal_client_id[:20] if settings.paypal_client_id else "NOT SET",
        "secret_prefix": settings.paypal_client_secret[:20] if settings.paypal_client_secret else "NOT SET",
        "mode": settings.paypal_mode,
        "client_id_length": len(settings.paypal_client_id) if settings.paypal_client_id else 0,
        "secret_length": len(settings.paypal_client_secret) if settings.paypal_client_secret else 0
    }


# ==============================================================================
# UI SUPPORT ENDPOINTS
# ==============================================================================

@app.get("/api/v1/tools", tags=["Tools"])
async def get_all_tools():
    """
    Get all registered tools with their metadata.
    Used by UI to display tool registry.
    """
    try:
        from src.tools.paypal_tools_expanded import get_all_paypal_tools, get_paypal_categories
        
        tools = get_all_paypal_tools()
        categories = get_paypal_categories()
        
        logger.info("formatting_tools_for_ui", count=len(tools))
        
        # Format tools for UI
        tools_data = []
        for tool in tools:
            try:
                tools_data.append({
                    "tool_id": tool.tool_id,
                    "name": tool.name,
                    "description": tool.description,
                    "category": tool.category,
                    "subcategory": tool.subcategory,
                    "http_method": tool.http_method,
                    "endpoint": tool.endpoint,
                    "parameters": [
                        {
                            "name": p.name,
                            "type": p.type.value if hasattr(p.type, 'value') else str(p.type),
                            "description": p.description,
                            "required": p.required,
                            "default": p.default,
                            "example": p.example
                        }
                        for p in tool.parameters
                    ],
                    "tags": tool.tags,
                    "examples": tool.examples
                })
            except Exception as tool_error:
                logger.error("error_formatting_tool", tool_id=tool.tool_id, error=str(tool_error))
                # Continue with other tools
        
        logger.info("tools_formatted_successfully", count=len(tools_data))
        
        return {
            "total_tools": len(tools_data),
            "categories": categories,
            "tools": tools_data
        }
    
    except Exception as e:
        logger.error("get_tools_failed", error=str(e))
        import traceback
        logger.error("get_tools_traceback", traceback=traceback.format_exc())
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/tools/categories", tags=["Tools"])
async def get_tool_categories():
    """
    Get all tool categories with counts.
    """
    try:
        from src.tools.paypal_tools_expanded import get_all_paypal_tools
        
        tools = get_all_paypal_tools()
        
        # Count tools by category
        category_counts = {}
        for tool in tools:
            category = tool.category
            if category not in category_counts:
                category_counts[category] = {
                    "name": category,
                    "count": 0,
                    "tools": []
                }
            category_counts[category]["count"] += 1
            category_counts[category]["tools"].append({
                "tool_id": tool.tool_id,
                "name": tool.name
            })
        
        return {
            "total_categories": len(category_counts),
            "categories": list(category_counts.values())
        }
    
    except Exception as e:
        logger.error("get_categories_failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/workflow/graph", tags=["Workflow"])
async def get_workflow_graph():
    """
    Get LangGraph workflow structure for visualization.
    """
    try:
        # Define the graph structure (matches actual implementation in workflow.py)
        nodes = [
            {"id": "prepare", "label": "Prepare", "type": "process", "description": "Initialize state and classify query type (MEMORY/RAG/SYSTEM/ACTION)"},
            {"id": "route", "label": "Route", "type": "router", "description": "Hierarchical tool routing: Category Router → Tool Router"},
            {"id": "plan", "label": "Plan", "type": "process", "description": "Create multi-step execution plan with DSPy"},
            {"id": "execute", "label": "Execute", "type": "action", "description": "Execute PayPal API calls with retry logic"},
            {"id": "synthesize", "label": "Synthesize", "type": "process", "description": "Format response and save to memory (all query types)"},
            {"id": "memory", "label": "Memory Handler", "type": "special", "description": "Answer questions about past interactions"},
            {"id": "rag", "label": "RAG Handler", "type": "special", "description": "Search documentation for 'how-to' queries"},
            {"id": "system", "label": "System Handler", "type": "special", "description": "Explain available tools and capabilities"},
            {"id": "error_handler", "label": "Error Handler", "type": "error", "description": "Handle failures gracefully with fallbacks"}
        ]
        
        edges = [
            # 4-way routing from prepare
            {"from": "prepare", "to": "route", "label": "action", "condition": "is_action_query"},
            {"from": "prepare", "to": "memory", "label": "memory", "condition": "is_memory_query"},
            {"from": "prepare", "to": "rag", "label": "rag", "condition": "is_rag_query"},
            {"from": "prepare", "to": "system", "label": "system", "condition": "is_system_query"},
            
            # Action query flow (route → plan → execute)
            {"from": "route", "to": "plan", "label": "success", "condition": "tools_found"},
            {"from": "route", "to": "error_handler", "label": "error", "condition": "no_tools"},
            {"from": "plan", "to": "execute", "label": ""},
            
            # Execute with retry and error handling
            {"from": "execute", "to": "execute", "label": "retry", "condition": "has_more_steps"},
            {"from": "execute", "to": "synthesize", "label": "done", "condition": "all_steps_complete"},
            {"from": "execute", "to": "error_handler", "label": "error", "condition": "max_retries"},
            
            # All paths converge to synthesize
            {"from": "memory", "to": "synthesize", "label": ""},
            {"from": "rag", "to": "synthesize", "label": ""},
            {"from": "system", "to": "synthesize", "label": ""},
            {"from": "error_handler", "to": "synthesize", "label": ""}
        ]
        
        return {
            "nodes": nodes,
            "edges": edges,
            "entry_point": "prepare",
            "end_point": "synthesize",
            "description": "4-way intelligent routing: MEMORY (past actions) | RAG (documentation) | SYSTEM (capabilities) | ACTION (API execution)"
        }
    
    except Exception as e:
        logger.error("get_workflow_graph_failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/analytics", tags=["Analytics"])
async def get_analytics():
    """
    Get system analytics and usage statistics.
    Note: This is a simplified version. In production, you'd query from a database.
    """
    try:
        logger.info("analytics_endpoint_called")
        from src.tools.paypal_tools_expanded import get_all_paypal_tools
        
        tools = get_all_paypal_tools()
        logger.info("tools_loaded_for_analytics", count=len(tools))
        
        # Get category distribution
        category_distribution = {}
        for tool in tools:
            try:
                category = tool.category
                category_distribution[category] = category_distribution.get(category, 0) + 1
            except Exception as e:
                logger.error("error_processing_tool_category", tool_id=getattr(tool, 'tool_id', 'unknown'), error=str(e))
        
        logger.info("category_distribution_computed", categories=len(category_distribution))
        
        result = {
            "total_tools": len(tools),
            "total_categories": len(category_distribution),
            "category_distribution": [
                {"name": k, "value": v}
                for k, v in category_distribution.items()
            ],
            "system_info": {
                "llm_provider": settings.llm_provider,
                "vector_dimension": settings.vector_dimension,
                "qdrant_url": settings.qdrant_url,
                "memory_enabled": True,
                "hierarchical_routing": True
            }
        }
        
        logger.info("analytics_response_prepared")
        return result
    
    except Exception as e:
        logger.error("get_analytics_failed", error=str(e))
        import traceback
        logger.error("get_analytics_traceback", traceback=traceback.format_exc())
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

