"""
State definition for LangGraph workflow.
Defines all state that flows through the agent system.
"""
from typing import TypedDict, List, Dict, Any, Optional, Annotated
import operator


class AgentState(TypedDict):
    """
    Complete state for the agent workflow.
    This flows through all nodes in the LangGraph.
    """
    # User input
    user_query: str
    user_id: str
    session_id: str
    
    # Query classification
    is_memory_query: bool  # True if asking about past actions
    is_system_query: bool  # True if asking about available tools/capabilities
    is_rag_query: bool  # True if asking for documentation/how-to guides
    
    # Routing phase
    retrieved_tools: Annotated[List[Dict[str, Any]], operator.add]
    routing_metadata: Optional[Dict[str, Any]]
    selected_category: Optional[str]
    routing_confidence: float
    
    # Planning phase
    execution_plan: Optional[Dict[str, Any]]
    current_step: int
    total_steps: int
    
    # Execution phase
    step_results: Annotated[List[Dict[str, Any]], operator.add]
    current_tool_id: Optional[str]
    execution_context: Dict[str, Any]  # Stores outputs from previous steps (e.g., invoice_id, payment_id)
    
    # Memory context
    short_term_memory: str
    long_term_memory: str
    
    # Error handling
    errors: Annotated[List[str], operator.add]
    retry_count: int
    max_retries: int
    
    # Final output
    final_response: Optional[str]
    success: bool
    
    # Metadata for observability
    metadata: Dict[str, Any]

