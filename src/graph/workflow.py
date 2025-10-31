"""
LangGraph Workflow Definition
Orchestrates the multi-agent system with state management and error handling.
"""
from typing import Dict, Any, Literal, List
from langgraph.graph import StateGraph, END
import dspy

from src.graph.state import AgentState
from src.agents.category_router_agent import CategoryRouterAgent
from src.agents.router_agent import RouterAgent
from src.agents.planner_agent import PlannerAgent
from src.agents.executor_agent import ExecutorAgent
from src.memory.memory_layer import MemoryLayer
from src.tools.registry import ToolRegistry
from src.llm.provider import get_llm
from src.config import settings
from src.utils.logger import get_logger

logger = get_logger(__name__)


class AgentWorkflow:
    """
    Main workflow orchestrator using LangGraph.
    Manages the flow: Router → Planner → Executor → Synthesizer
    """
    
    def __init__(self, tool_registry: ToolRegistry):
        """
        Initialize the workflow with all components.
        
        Args:
            tool_registry: ToolRegistry instance
        """
        self.tool_registry = tool_registry
        
        # Get LLM for agents
        llm_instance = get_llm(temperature=0.1)
        
        # Configure DSPy based on provider
        if settings.llm_provider == "gemini":
            # For Gemini, configure DSPy to use Google's API
            self.dspy_lm = dspy.Google(
                model=settings.gemini_model,
                api_key=settings.gemini_api_key
            )
        elif settings.llm_provider == "azure":
            # For Azure, use AzureOpenAI
            self.dspy_lm = dspy.AzureOpenAI(
                api_base=settings.azure_openai_endpoint,
                api_key=settings.azure_openai_api_key,
                deployment_id=settings.azure_openai_deployment,
                api_version=settings.azure_openai_api_version
            )
        else:
            # Default to OpenAI
            self.dspy_lm = dspy.OpenAI(
                model="gpt-4",
                api_key=settings.openai_api_key
            )
        
        # Set DSPy settings globally
        dspy.settings.configure(lm=self.dspy_lm)
        
        # Initialize agents - Hierarchical Routing
        # Level 1: Category Router (select from 8 categories)
        # Level 2: Tool Router (select from ~5 tools in category)
        self.category_router = CategoryRouterAgent(self.dspy_lm)
        self.tool_router = RouterAgent(tool_registry, self.dspy_lm)
        self.planner = PlannerAgent(self.dspy_lm)
        self.executor = ExecutorAgent(self.dspy_lm)
        
        # Build graph
        self.graph = self._build_graph()
        
        # Memory layers (keyed by user_id)
        self.memory_layers: Dict[str, MemoryLayer] = {}
        
        logger.info("workflow_initialized")
    
    def _build_graph(self) -> StateGraph:
        """Build the LangGraph workflow."""
        workflow = StateGraph(AgentState)
        
        # Add nodes
        workflow.add_node("prepare", self._prepare_node)
        workflow.add_node("route", self._route_node)
        workflow.add_node("plan", self._plan_node)
        workflow.add_node("execute", self._execute_node)
        workflow.add_node("synthesize", self._synthesize_node)
        workflow.add_node("error_handler", self._error_handler_node)
        workflow.add_node("memory", self._memory_handler_node)  # Memory query handler
        workflow.add_node("system", self._system_handler_node)  # System/capability query handler
        workflow.add_node("rag", self._rag_handler_node)  # RAG documentation query handler
        
        # Define edges
        workflow.set_entry_point("prepare")
        
        # Conditional edge after prepare: memory / rag / system / action?
        workflow.add_conditional_edges(
            "prepare",
            self._should_route_or_memory,
            {
                "route": "route",
                "memory": "memory",
                "system": "system",
                "rag": "rag"
            }
        )
        
        # Conditional edge after routing (for action queries)
        workflow.add_conditional_edges(
            "route",
            self._should_continue_after_routing,
            {
                "plan": "plan",
                "error": "error_handler"
            }
        )
        
        workflow.add_edge("plan", "execute")
        
        # Conditional edge after execution
        workflow.add_conditional_edges(
            "execute",
            self._should_continue_after_execution,
            {
                "retry": "execute",
                "synthesize": "synthesize",
                "error": "error_handler"
            }
        )
        
        workflow.add_edge("error_handler", "synthesize")
        workflow.add_edge("memory", "synthesize")  # Memory queries go to synthesize
        workflow.add_edge("system", "synthesize")  # System queries go to synthesize
        workflow.add_edge("rag", "synthesize")  # RAG queries go to synthesize
        workflow.add_edge("synthesize", END)
        
        return workflow.compile()
    
    def _get_memory_layer(self, user_id: str) -> MemoryLayer:
        """Get or create memory layer for user."""
        if user_id not in self.memory_layers:
            self.memory_layers[user_id] = MemoryLayer(user_id)
        return self.memory_layers[user_id]
    
    def _prepare_node(self, state: AgentState) -> AgentState:
        """Prepare state and load memory context."""
        logger.info("prepare_node_entered")
        
        user_id = state["user_id"]
        memory = self._get_memory_layer(user_id)
        
        # Get memory context
        context = memory.get_combined_context(state["user_query"])
        
        state["short_term_memory"] = context["short_term"]
        state["long_term_memory"] = context["long_term"]
        state["current_step"] = 0
        state["retry_count"] = 0
        state["max_retries"] = 3
        state["success"] = False
        state["execution_context"] = {}  # Initialize context for multi-step execution
        state["metadata"] = {"stage": "prepare"}
        
        # Check query type: MEMORY / SYSTEM / ACTION
        logger.info("checking_query_type", query=state["user_query"][:50])
        
        try:
            is_memory = self._is_memory_query(state["user_query"], state["short_term_memory"])
            query_type = getattr(self, '_last_query_type', 'ACTION')
            
            state["is_memory_query"] = is_memory
            state["is_system_query"] = (query_type == "SYSTEM")
            state["is_rag_query"] = (query_type == "RAG")
            state["metadata"]["query_type"] = query_type.lower()
            
            if is_memory:
                logger.warning("MEMORY_QUERY_DETECTED", query=state["user_query"][:50])
                print(f"\n{'='*80}\nPREPARE NODE: MEMORY QUERY DETECTED\nQuery: {state['user_query']}\n{'='*80}\n")
            elif query_type == "RAG":
                logger.warning("RAG_QUERY_DETECTED", query=state["user_query"][:50])
                print(f"\n{'='*80}\nPREPARE NODE: RAG QUERY DETECTED\nQuery: {state['user_query']}\n{'='*80}\n")
            elif query_type == "SYSTEM":
                logger.warning("SYSTEM_QUERY_DETECTED", query=state["user_query"][:50])
                print(f"\n{'='*80}\nPREPARE NODE: SYSTEM QUERY DETECTED\nQuery: {state['user_query']}\n{'='*80}\n")
            else:
                logger.info("action_query_detected", query=state["user_query"][:50])
        except Exception as e:
            logger.error("query_type_check_failed", error=str(e))
            state["is_memory_query"] = False
            state["is_system_query"] = False
            state["is_rag_query"] = False
            state["metadata"]["query_type"] = "action"
        
        logger.warning("PREPARE_NODE_COMPLETE", 
                      is_memory=state.get("is_memory_query"),
                      is_system=state.get("is_system_query"),
                      is_rag=state.get("is_rag_query"))
        return state
    
    def _is_memory_query(self, query: str, recent_context: str = "") -> bool:
        """
        Use LLM to classify query type: MEMORY / RAG / SYSTEM / ACTION (4 types).
        Returns True if MEMORY query, stores full type in self._last_query_type.
        
        Args:
            query: User's current query
            recent_context: Recent conversation history for context-aware classification
        """
        import dspy
        
        # Define classification signature
        class QueryTypeSignature(dspy.Signature):
            """Classify user query into MEMORY, RAG, SYSTEM, or ACTION type."""
            
            query = dspy.InputField(desc="User's query")
            recent_context = dspy.InputField(desc="Recent conversation context (last 2 exchanges)")
            
            query_type = dspy.OutputField(
                desc="Either 'MEMORY', 'RAG', 'SYSTEM', or 'ACTION'. Examples:\n\n"
                     "MEMORY (asking about past actions in this conversation):\n"
                     "- 'What invoice did I create?' → MEMORY\n"
                     "- 'Show my last payment' → MEMORY\n"
                     "- 'What did I do earlier?' → MEMORY\n\n"
                     "RAG (asking HOW TO do something, requesting documentation/guides, or follow-up questions about explanations):\n"
                     "- 'How do I create an invoice?' → RAG\n"
                     "- 'What fields are required for a payment?' → RAG\n"
                     "- 'Explain the difference between authorize and capture' → RAG\n"
                     "- 'What is HATEOAS?' → RAG\n"
                     "- 'How do I handle webhooks?' → RAG\n"
                     "- 'How to cancel a subscription?' → RAG\n"
                     "- 'What are billing cycles?' → RAG\n"
                     "- 'Can you explain me even more' (follow-up to previous explanation) → RAG\n"
                     "- 'Tell me more about that' (follow-up) → RAG\n"
                     "- 'Give me more details' (follow-up) → RAG\n"
                     "- 'I don't understand' (follow-up) → RAG\n\n"
                     "SYSTEM (asking about available tools/capabilities in the agent):\n"
                     "- 'What tools are available for invoices?' → SYSTEM\n"
                     "- 'Can you create subscriptions?' → SYSTEM\n"
                     "- 'What payment tools do you have?' → SYSTEM\n"
                     "- 'List all invoice-related tools' → SYSTEM\n\n"
                     "ACTION (executing PayPal API right now, creating/fetching actual data):\n"
                     "- 'Create an invoice for $100' → ACTION\n"
                     "- 'Show order details for ORDER-123' → ACTION\n"
                     "- 'List my invoices' → ACTION\n"
                     "- 'Process a payment of $500' → ACTION"
            )
            reasoning = dspy.OutputField(desc="Brief explanation")
        
        try:
            # Use existing DSPy LM
            classifier = dspy.Predict(QueryTypeSignature)
            
            # Extract last 2 exchanges for context (keep it concise)
            context_summary = recent_context[-500:] if recent_context else "No prior context"
            
            result = classifier(query=query, recent_context=context_summary)
            
            query_type = result.query_type.strip().upper()
            
            logger.info("query_classification",
                       query=query[:50],
                       classified_as=query_type,
                       reasoning=result.reasoning[:100])
            
            # Store query type in state for routing
            self._last_query_type = query_type
            
            return query_type == "MEMORY"
        
        except Exception as e:
            logger.error("query_classification_failed", error=str(e))
            self._last_query_type = "ACTION"
            return False
    
    def _route_node(self, state: AgentState) -> AgentState:
        """
        Hierarchical routing: Level 1 (Category) → Level 2 (Tool).
        
        This is the KEY to scalability:
            - Level 1: LLM sees 8 categories → picks 1
            - Level 2: LLM sees ~5 tools in that category → picks top tools
            - Total: LLM never sees more than 10 options
        """
        logger.info("hierarchical_route_node_entered")
        
        # LEVEL 1: Category Routing
        category_result = self.category_router.route(
            query=state["user_query"],
            conversation_context=state["short_term_memory"]
        )
        
        selected_category = category_result["selected_category"]
        category_confidence = category_result["confidence"]
        
        logger.info("category_selected", 
                   category=selected_category, 
                   confidence=category_confidence)
        
        # LEVEL 2: Tool Routing (within selected category)
        tools, tool_metadata = self.tool_router.route(
            query=state["user_query"],
            conversation_context=state["short_term_memory"],
            category_filter=selected_category  # Only search in this category!
        )
        
        # Combine metadata from both levels
        combined_metadata = {
            "level_1_category": selected_category,
            "level_1_confidence": category_confidence,
            "level_1_reasoning": category_result["reasoning"],
            "level_2_tools": len(tools),
            "level_2_confidence": tool_metadata.get("confidence", 0.0),
            "level_2_reasoning": tool_metadata.get("reasoning", ""),
            "hierarchical": True,
            "stage": "hierarchical_routing"
        }
        
        state["retrieved_tools"] = tools
        state["routing_metadata"] = combined_metadata
        state["routing_confidence"] = min(category_confidence, tool_metadata.get("confidence", 0.0))
        state["selected_category"] = selected_category
        state["metadata"]["stage"] = "route"
        state["metadata"]["hierarchical"] = True
        
        logger.info("hierarchical_routing_complete", 
                   category=selected_category, 
                   tools_found=len(tools))
        
        return state
    
    def _plan_node(self, state: AgentState) -> AgentState:
        """Plan execution steps."""
        logger.info("plan_node_entered")
        
        plan = self.planner.plan(
            query=state["user_query"],
            available_tools=state["retrieved_tools"],
            memory_context=state["long_term_memory"]
        )
        
        state["execution_plan"] = plan
        state["total_steps"] = len(plan.get("steps", []))
        state["metadata"]["stage"] = "plan"
        
        return state
    
    def _execute_node(self, state: AgentState) -> AgentState:
        """Execute the current step in the plan."""
        logger.info("execute_node_entered")
        
        plan = state["execution_plan"]
        if not plan or not plan.get("success"):
            state["errors"].append("No valid execution plan")
            return state
        
        steps = plan.get("steps", [])
        current_step_idx = state["current_step"]
        
        if current_step_idx >= len(steps):
            # All steps completed
            state["success"] = True
            return state
        
        # Get current step
        step = steps[current_step_idx]
        tool_id = step.get("tool_id")
        
        # Find tool in retrieved tools
        tool_schema = None
        for tool in state["retrieved_tools"]:
            if tool["tool_id"] == tool_id:
                tool_schema = tool
                break
        
        if not tool_schema:
            state["errors"].append(f"Tool {tool_id} not found in retrieved tools")
            return state
        
        # Execute tool with execution context for multi-step workflows
        result = self.executor.execute(
            tool_id=tool_id,
            tool_schema=tool_schema,
            user_query=state["user_query"],
            conversation_context=state["short_term_memory"],
            execution_context=state["execution_context"]  # Pass context from previous steps
        )
        
        # Store result
        state["step_results"].append({
            "step": current_step_idx + 1,
            "tool_id": tool_id,
            "success": result.success,
            "result": result.result,
            "error": result.error
        })
        
        # Move to next step if successful
        if result.success:
            # Extract key outputs and add to execution context for next steps
            self._update_execution_context(state, tool_id, result.result)
            
            state["current_step"] += 1
            state["retry_count"] = 0  # Reset retry count on success
        else:
            state["retry_count"] += 1
        
        state["metadata"]["stage"] = "execute"
        
        return state
    
    def _synthesize_node(self, state: AgentState) -> AgentState:
        """Synthesize final response from execution results."""
        logger.info("synthesize_node_entered")
        
        response_preview = (state.get('final_response') or 'NONE')[:50]
        print(f"\n{'='*80}\nSYNTHESIZE NODE ENTERED\nhas final_response: {bool(state.get('final_response'))}\nis_memory_query: {state.get('is_memory_query')}\nfinal_response preview: {response_preview}\n{'='*80}\n")
        
        # If memory, rag, or system handler already set a response, preserve it!
        if state.get("final_response") and (state.get("is_memory_query") or state.get("is_system_query") or state.get("is_rag_query")):
            response_text = state["final_response"]
            if state.get("is_memory_query"):
                query_type = "MEMORY"
            elif state.get("is_rag_query"):
                query_type = "RAG"
            else:
                query_type = "SYSTEM"
            
            logger.warning(f"PRESERVING_{query_type}_RESPONSE!!!", response=(response_text or "")[:50])
            print(f"\n{'='*80}\nPRESERVING {query_type} RESPONSE\nResponse: {response_text}\n{'='*80}\n")
            state["metadata"]["stage"] = "synthesize"
            
            # CRITICAL FIX: Save RAG/memory/system responses to memory too!
            # This enables follow-up questions and contextual conversations
            user_id = state["user_id"]
            memory = self._get_memory_layer(user_id)
            memory.add_interaction(
                user_message=state["user_query"],
                assistant_message=response_text,
                metadata=state["metadata"]
            )
            
            logger.info("rag_memory_system_interaction_saved",
                       user_id=user_id,
                       query_type=query_type,
                       query=state["user_query"][:50],
                       response=response_text[:100])
            
            return state
        
        # Build response based on execution results
        if state.get("errors"):
            response = self._format_error_response(state["errors"])
        elif state["step_results"]:
            response = self._format_success_response(state["step_results"])
        else:
            response = "I couldn't process your request. Please try rephrasing."
        
        state["final_response"] = response
        state["metadata"]["stage"] = "synthesize"
        
        # Save to memory
        user_id = state["user_id"]
        memory = self._get_memory_layer(user_id)
        memory.add_interaction(
            user_message=state["user_query"],
            assistant_message=response,
            metadata=state["metadata"]
        )
        
        logger.info("interaction_saved_to_memory",
                   user_id=user_id,
                   query=state["user_query"][:50],
                   response=response[:100])
        
        return state
    
    def _error_handler_node(self, state: AgentState) -> AgentState:
        """Handle errors gracefully."""
        logger.info("error_handler_node_entered")
        
        state["final_response"] = self._format_error_response(state["errors"]) if state.get("errors") else "I couldn't process your request. Please try rephrasing."
        state["success"] = False
        state["metadata"]["stage"] = "error_handler"
        
        return state
    
    def _memory_handler_node(self, state: AgentState) -> AgentState:
        """Handle memory/history queries with natural, conversational responses."""
        logger.error("MEMORY_HANDLER_NODE_ENTERED!!!", query=state["user_query"][:50])
        print(f"\n{'='*80}\nMEMORY HANDLER NODE EXECUTING\nQuery: {state['user_query']}\n{'='*80}\n")
        
        user_id = state["user_id"]
        memory = self._get_memory_layer(user_id)
        
        # Get recent interactions from memory
        query_lower = state["user_query"].lower()
        
        # Extract what they're asking about
        if "invoice" in query_lower:
            topic = "invoice"
        elif "payment" in query_lower:
            topic = "payment"
        elif "order" in query_lower:
            topic = "order"
        elif "subscription" in query_lower:
            topic = "subscription"
        else:
            topic = "transaction"
        
        # Parse memory using LLM (robust for any format!)
        memory_text = state["short_term_memory"]
        
        logger.info("memory_content_check", 
                   has_memory=bool(memory_text), 
                   memory_length=len(memory_text) if memory_text else 0,
                   memory_preview=memory_text[:200] if memory_text else "EMPTY")
        
        if memory_text and len(memory_text) > 20:
            # Use LLM to extract answer from memory
            import dspy
            
            class MemoryAnswerSignature(dspy.Signature):
                """Answer user's question based on their recent conversation history."""
                
                user_question = dspy.InputField(desc="What the user is asking about")
                conversation_history = dspy.InputField(desc="Recent messages and actions from this user")
                
                answer = dspy.OutputField(
                    desc="Brief 1-2 sentence answer to the user's question based on their history. "
                         "If no relevant info found, say 'I don't see that in your recent history.'"
                )
            
            try:
                answerer = dspy.Predict(MemoryAnswerSignature)
                result = answerer(
                    user_question=state["user_query"],
                    conversation_history=memory_text[:1000]  # Last 1000 chars
                )
                
                answer_text = (result.answer or "").strip()
                # Remove common LLM prefixes like "Answer:", "Response:", etc.
                for prefix in ["Answer:", "Response:", "Here's what I found:", "Based on your history:"]:
                    if answer_text.startswith(prefix):
                        answer_text = answer_text[len(prefix):].strip()
                
                state["final_response"] = answer_text if answer_text else "I couldn't find that information in your recent history."
                logger.info("llm_memory_extraction_success", 
                           answer_length=len(state["final_response"]))
            
            except Exception as e:
                logger.error("llm_memory_extraction_failed", error=str(e))
                # Simple fallback: show first relevant line
                lines = memory_text.split('\n')
                relevant_lines = [line for line in lines if topic in line.lower() or 'ID:' in line or '$' in line]
                if relevant_lines:
                    state["final_response"] = relevant_lines[0][:150]
                else:
                    state["final_response"] = f"Your last action: {memory_text[:100].strip()}"
        else:
            state["final_response"] = f"I don't see any recent {topic}s in your history yet."
        
        state["success"] = True
        state["metadata"]["stage"] = "memory"
        state["metadata"]["query_type"] = "memory"
        state["metadata"]["memory_topic"] = topic
        state["metadata"]["workflow_path"] = ["prepare", "memory", "synthesize"]
        state["metadata"]["nodes_visited"] = 3
        
        # Save this query to memory
        memory.add_interaction(
            user_message=state["user_query"],
            assistant_message=state["final_response"],
            metadata=state["metadata"]
        )
        
        logger.info("memory_query_handled", topic=topic, response_length=len(state["final_response"]))
        
        print(f"\n{'='*80}\nMEMORY HANDLER COMPLETE\nFinal Response: {state['final_response']}\nSuccess: {state['success']}\nis_memory_query: {state.get('is_memory_query')}\n{'='*80}\n")
        response_for_log = state.get("final_response") or ""
        logger.error("MEMORY_HANDLER_RETURNING", 
                    has_final_response=bool(state.get("final_response")),
                    is_memory_query=state.get("is_memory_query"),
                    response_preview=response_for_log[:50])
        
        return state
    
    def _system_handler_node(self, state: AgentState) -> AgentState:
        """Handle system/capability queries - answer questions about available tools."""
        logger.error("SYSTEM_HANDLER_NODE_ENTERED!!!", query=state["user_query"][:50])
        print(f"\n{'='*80}\nSYSTEM HANDLER NODE EXECUTING\nQuery: {state['user_query']}\n{'='*80}\n")
        
        query_lower = state["user_query"].lower()
        
        # Get all available tools
        from src.tools.paypal_tools_expanded import get_all_paypal_tools, get_paypal_categories
        tools = get_all_paypal_tools()
        categories = get_paypal_categories()
        
        # Use LLM to answer question about tools
        import dspy
        
        # Prepare tool information
        tool_info = f"Available Tools ({len(tools)} total):\n\n"
        tool_info += f"Categories: {', '.join(categories)}\n\n"
        
        # Group tools by category
        tools_by_category = {}
        for tool in tools:
            if tool.category not in tools_by_category:
                tools_by_category[tool.category] = []
            tools_by_category[tool.category].append({
                "name": tool.name,
                "description": tool.description,
                "tool_id": tool.tool_id
            })
        
        # Format tool info
        for category, category_tools in tools_by_category.items():
            tool_info += f"\n{category} ({len(category_tools)} tools):\n"
            for t in category_tools[:5]:  # Show first 5 per category
                tool_info += f"  - {t['name']}: {t['description'][:80]}\n"
            if len(category_tools) > 5:
                tool_info += f"  ... and {len(category_tools) - 5} more\n"
        
        class SystemAnswerSignature(dspy.Signature):
            """Answer user's question about system capabilities and available tools."""
            
            user_question = dspy.InputField(desc="What the user is asking about system capabilities")
            available_tools = dspy.InputField(desc="Information about all available tools and categories")
            
            answer = dspy.OutputField(
                desc="Brief, conversational 2-3 sentence answer about the system's capabilities. "
                     "Be specific and mention actual tool names when relevant."
            )
        
        try:
            answerer = dspy.Predict(SystemAnswerSignature)
            result = answerer(
                user_question=state["user_query"],
                available_tools=tool_info
            )
            
            # Extract ONLY the answer portion
            full_response = (result.answer or "").strip()
            
            # Look for "Answer:" in the response and extract only that part
            if "Answer:" in full_response:
                # Extract everything after "Answer:"
                answer_text = full_response.split("Answer:")[-1].strip()
            else:
                answer_text = full_response
            
            # Remove common prefixes
            for prefix in ["Response:", "Here's what I found:", "Based on the available tools:"]:
                if answer_text.startswith(prefix):
                    answer_text = answer_text[len(prefix):].strip()
            
            # If we still have input prompt in the response, try harder to extract
            if "User Question:" in answer_text or "Available Tools:" in answer_text:
                # Something went wrong, use fallback
                logger.warning("system_answer_contains_prompt", using_fallback=True)
                raise Exception("Answer contained full prompt")
            
            state["final_response"] = answer_text
            logger.info("llm_system_answer_success", answer_length=len(answer_text))
        
        except Exception as e:
            logger.error("llm_system_answer_failed", error=str(e))
            # Fallback: provide intelligent answer based on query
            query_keywords = query_lower.split()
            
            # Check for specific category mentions
            category_mentioned = None
            for category in categories:
                if category.lower() in query_lower:
                    category_mentioned = category
                    break
            
            if category_mentioned:
                # Count tools in this category
                category_tools = [t for t in tools if t.category == category_mentioned]
                tool_names = [t.name for t in category_tools[:5]]
                state["final_response"] = f"Yes! I have {len(category_tools)} {category_mentioned} tools: {', '.join(tool_names)}"
                if len(category_tools) > 5:
                    state["final_response"] += f", and {len(category_tools) - 5} more."
            else:
                # Find relevant tools by keyword
                relevant_tools = [t for t in tools if any(keyword in t.name.lower() or keyword in t.description.lower() 
                                                           for keyword in query_keywords)]
                if relevant_tools:
                    tool_names = [t.name for t in relevant_tools[:5]]
                    state["final_response"] = f"I have {len(relevant_tools)} tools for that: {', '.join(tool_names)}"
                    if len(relevant_tools) > 5:
                        state["final_response"] += f", and {len(relevant_tools) - 5} more."
                else:
                    state["final_response"] = f"I have {len(tools)} tools across {len(categories)} categories: {', '.join(categories)}."
        
        state["success"] = True
        state["metadata"]["stage"] = "system"
        state["metadata"]["query_type"] = "system"
        state["metadata"]["tools_mentioned"] = len(tools)
        state["metadata"]["workflow_path"] = ["prepare", "system", "synthesize"]
        state["metadata"]["nodes_visited"] = 3
        
        logger.info("system_query_handled", response_length=len(state["final_response"]))
        
        print(f"\n{'='*80}\nSYSTEM HANDLER COMPLETE\nFinal Response: {state['final_response']}\n{'='*80}\n")
        
        return state
    
    def _rag_handler_node(self, state: AgentState) -> AgentState:
        """Handle RAG queries - answer documentation questions using retrieved context."""
        logger.error("RAG_HANDLER_NODE_ENTERED!!!", query=state["user_query"][:50])
        print(f"\n{'='*80}\nRAG HANDLER NODE EXECUTING\nQuery: {state['user_query']}\n{'='*80}\n")
        
        try:
            from src.llm.embeddings import get_embedding_provider
            from qdrant_client import QdrantClient
            import dspy
            
            # Initialize clients
            embedding_provider = get_embedding_provider()
            qdrant_client = QdrantClient(url=settings.qdrant_url, api_key=settings.qdrant_api_key or None)
            
            # Step 1: Generate embedding for user query
            query_embedding = embedding_provider.embed_text(state["user_query"])
            logger.info("query_embedding_generated", query=state["user_query"][:50])
            
            # Step 2: Semantic search in Qdrant
            search_results = qdrant_client.search(
                collection_name=settings.docs_collection,
                query_vector=query_embedding,
                limit=3,  # Top 3 most relevant docs
                with_payload=True
            )
            
            logger.info("rag_search_complete", results_found=len(search_results))
            print(f"  Found {len(search_results)} relevant documents")
            
            if not search_results:
                state["final_response"] = "I couldn't find relevant documentation for that question. Try rephrasing or ask about a specific PayPal API feature."
                state["success"] = True
                return state
            
            # Step 3: Build context from retrieved docs
            context = "**Retrieved Documentation:**\n\n"
            sources = []
            
            for i, result in enumerate(search_results, 1):
                payload = result.payload
                score = result.score
                
                print(f"    [{i}] {payload['question']} (score: {score:.3f})")
                
                context += f"**Document {i}** (relevance: {score:.2f}):\n"
                context += f"Q: {payload['question']}\n"
                context += f"A: {payload['answer']}\n"
                context += f"Source: {payload['source']}\n\n"
                
                sources.append({
                    "question": payload['question'],
                    "source": payload['source'],
                    "score": score
                })
            
            # Step 4: Use LLM to synthesize answer
            class RAGAnswerSignature(dspy.Signature):
                """Answer user's question based on retrieved PayPal API documentation."""
                
                user_question = dspy.InputField(desc="User's question about PayPal API")
                documentation_context = dspy.InputField(desc="Retrieved relevant documentation")
                
                answer = dspy.OutputField(
                    desc="Clear, detailed answer based on the documentation. "
                         "Include specific details like endpoints, field names, and examples when available. "
                         "Be conversational and helpful. 2-4 sentences."
                )
            
            answerer = dspy.Predict(RAGAnswerSignature)
            result = answerer(
                user_question=state["user_query"],
                documentation_context=context[:2000]  # Limit context size
            )
            
            # Extract ONLY the answer portion (avoid prompt contamination)
            full_response = (result.answer or "").strip()
            
            # Look for "Answer:" in the response and extract only that part
            if "Answer:" in full_response:
                # Extract everything after the last "Answer:"
                answer_text = full_response.split("Answer:")[-1].strip()
            else:
                answer_text = full_response
            
            # Remove common prefixes
            for prefix in ["Response:", "Based on the documentation:", "Here's what I found:"]:
                if answer_text.startswith(prefix):
                    answer_text = answer_text[len(prefix):].strip()
            
            # If still contaminated with input prompt, use fallback
            if "User Question:" in answer_text or "Documentation Context:" in answer_text:
                logger.warning("rag_answer_contains_prompt", using_fallback=True)
                # Fallback: use first relevant doc directly
                answer_text = f"Based on the PayPal documentation: {search_results[0].payload['answer'][:300]}"
            
            # Ensure we have a valid answer
            if not answer_text or len(answer_text) < 10:
                answer_text = f"Based on the documentation: {search_results[0].payload['answer'][:300]}"
            
            # Add source attribution
            source_list = ", ".join([s['source'] for s in sources[:2]])
            final_answer = f"{answer_text}\n\n📚 Source: {source_list}"
            
            state["final_response"] = final_answer
            state["success"] = True
            state["metadata"]["stage"] = "rag"
            state["metadata"]["query_type"] = "rag"
            state["metadata"]["sources"] = sources
            state["metadata"]["workflow_path"] = ["prepare", "rag", "synthesize"]
            state["metadata"]["nodes_visited"] = 3
            
            logger.info("rag_query_handled", 
                       response_length=len(final_answer),
                       sources_used=len(sources))
            
            print(f"\n{'='*80}\nRAG HANDLER COMPLETE\nAnswer: {answer_text[:100]}...\nSources: {len(sources)}\n{'='*80}\n")
            
        except Exception as e:
            logger.error("rag_handler_failed", error=str(e))
            import traceback
            traceback.print_exc()
            state["final_response"] = f"I encountered an error searching the documentation: {str(e)}"
            state["success"] = False
        
        return state
    
    def _should_route_or_memory(self, state: AgentState) -> Literal["route", "memory", "system", "rag"]:
        """Decide after prepare: route to action/memory/system/rag based on query type."""
        is_memory = state.get("is_memory_query", False)
        is_system = state.get("is_system_query", False)
        is_rag = state.get("is_rag_query", False)
        
        # Determine decision
        if is_memory:
            decision = "memory"
        elif is_rag:
            decision = "rag"
        elif is_system:
            decision = "system"
        else:
            decision = "route"
        
        logger.warning("CONDITIONAL_CHECK", 
                      is_memory_query=is_memory,
                      is_system_query=is_system,
                      is_rag_query=is_rag,
                      decision=decision,
                      query=state["user_query"][:50])
        
        if is_memory:
            logger.warning("RETURNING_MEMORY", query=state["user_query"][:50])
            return "memory"
        elif is_rag:
            logger.warning("RETURNING_RAG", query=state["user_query"][:50])
            return "rag"
        elif is_system:
            logger.warning("RETURNING_SYSTEM", query=state["user_query"][:50])
            return "system"
        
        logger.info("RETURNING_ROUTE", query=state["user_query"][:50])
        return "route"
    
    def _should_continue_after_routing(self, state: AgentState) -> Literal["plan", "error"]:
        """Decide whether to continue to planning or handle error."""
        if state["retrieved_tools"] and state["routing_confidence"] > 0.3:
            return "plan"
        return "error"
    
    def _should_continue_after_execution(
        self,
        state: AgentState
    ) -> Literal["retry", "synthesize", "error"]:
        """
        Decide whether to retry, continue, or error after execution.
        
        Key logic:
        1. Stop if we've exceeded max retries for current step
        2. Stop if total executions exceed safety limit (prevent runaway)
        3. Move to next step if current succeeded
        4. Synthesize if all steps complete
        """
        # Safety: Global execution limit (prevent runaway loops)
        total_executions = len(state["step_results"])
        MAX_TOTAL_EXECUTIONS = 10  # Hard limit regardless of retries
        
        if total_executions >= MAX_TOTAL_EXECUTIONS:
            logger.error("global_execution_limit_exceeded", 
                        total_executions=total_executions,
                        max=MAX_TOTAL_EXECUTIONS)
            return "error"
        
        # Check if we've exceeded max retries for current step
        if state["retry_count"] >= state["max_retries"]:
            logger.warning("max_retries_exceeded_for_step", 
                          retry_count=state["retry_count"],
                          current_step=state["current_step"])
            # Give up on this step and move to error
            return "error"
        
        # Check if all steps completed successfully
        if state["current_step"] >= state["total_steps"]:
            logger.info("all_steps_completed", 
                       current=state["current_step"], 
                       total=state["total_steps"])
            return "synthesize"
        
        # Check if last step failed
        if state["step_results"] and not state["step_results"][-1]["success"]:
            # Only retry if we haven't hit max retries yet
            if state["retry_count"] < state["max_retries"]:
                logger.info("retrying_failed_step", 
                           step=state["current_step"], 
                           retry=state["retry_count"] + 1,
                           max_retries=state["max_retries"])
                return "retry"
            else:
                # Max retries reached for this step - give up
                logger.warning("step_failed_permanently", 
                              step=state["current_step"],
                              retries=state["retry_count"])
                return "error"
        
        # Last step succeeded and there are more steps - continue to next step
        if state["current_step"] < state["total_steps"]:
            logger.info("continuing_to_next_step", 
                       current=state["current_step"], 
                       total=state["total_steps"])
            return "retry"  # "retry" means loop back to execute node for next step
        
        # Fallback to synthesize
        return "synthesize"
    
    def _update_execution_context(self, state: AgentState, tool_id: str, result_data: Dict[str, Any]):
        """
        Extract key outputs from tool execution and store in execution_context.
        This enables multi-step workflows where step N+1 uses outputs from step N.
        
        Example:
            Step 1: create_invoice → stores invoice_id="INV2-ABC-123"
            Step 2: send_invoice uses ${invoice_id} from context
        
        Args:
            state: Current agent state
            tool_id: The tool that was just executed
            result_data: The result data from the tool execution
        """
        context = state["execution_context"]
        
        # Extract IDs based on tool type
        if "invoice" in tool_id:
            if "id" in result_data:
                context["invoice_id"] = result_data["id"]
                context["last_invoice_id"] = result_data["id"]
                logger.info("context_updated", key="invoice_id", value=result_data["id"])
            if "invoice_number" in result_data.get("detail", {}):
                context["invoice_number"] = result_data["detail"]["invoice_number"]
        
        elif "order" in tool_id:
            if "id" in result_data:
                context["order_id"] = result_data["id"]
                context["last_order_id"] = result_data["id"]
                logger.info("context_updated", key="order_id", value=result_data["id"])
        
        elif "payment" in tool_id or "capture" in tool_id:
            if "id" in result_data:
                context["payment_id"] = result_data["id"]
                context["last_payment_id"] = result_data["id"]
                logger.info("context_updated", key="payment_id", value=result_data["id"])
            if "capture_id" in result_data:
                context["capture_id"] = result_data["capture_id"]
        
        elif "authorization" in tool_id:
            if "id" in result_data:
                context["authorization_id"] = result_data["id"]
                context["last_authorization_id"] = result_data["id"]
                logger.info("context_updated", key="authorization_id", value=result_data["id"])
        
        elif "subscription" in tool_id:
            if "id" in result_data:
                context["subscription_id"] = result_data["id"]
                context["last_subscription_id"] = result_data["id"]
                logger.info("context_updated", key="subscription_id", value=result_data["id"])
            if "plan_id" in result_data:
                context["plan_id"] = result_data["plan_id"]
        
        elif "dispute" in tool_id:
            if "dispute_id" in result_data:
                context["dispute_id"] = result_data["dispute_id"]
                logger.info("context_updated", key="dispute_id", value=result_data["dispute_id"])
        
        elif "payout" in tool_id:
            if "batch_header" in result_data and "payout_batch_id" in result_data["batch_header"]:
                context["payout_batch_id"] = result_data["batch_header"]["payout_batch_id"]
                logger.info("context_updated", key="payout_batch_id", 
                           value=result_data["batch_header"]["payout_batch_id"])
        
        # Always store the last result for generic access
        context["last_result"] = result_data
        context["last_tool_id"] = tool_id
        
        logger.info("execution_context_updated", 
                   tool_id=tool_id, 
                   context_keys=list(context.keys()))
    
    def _format_success_response(self, results: List[Dict[str, Any]]) -> str:
        """Format successful execution results into natural language."""
        if len(results) == 1:
            result = results[0]
            if result["success"]:
                data = result.get("result", {})
                return self._format_single_result(result["tool_id"], data)
            else:
                return f"I encountered an error: {result.get('error', 'Unknown error')}"
        
        # Multiple steps - but if they're all the same tool (duplicates), just show the first success
        unique_tools = set(r["tool_id"] for r in results)
        if len(unique_tools) == 1 and len(results) > 1:
            # Multiple executions of same tool - just show the first successful one
            for result in results:
                if result["success"]:
                    data = result.get("result", {})
                    return self._format_single_result(result["tool_id"], data)
            # All failed
            return f"I encountered an error: {results[-1].get('error', 'All attempts failed')}"
        
        # Truly multiple different steps
        response_parts = ["I've completed your request with the following steps:"]
        for i, result in enumerate(results, 1):
            if result["success"]:
                data = result.get("result", {})
                formatted = self._format_single_result(result["tool_id"], data)
                response_parts.append(f"{i}. {formatted}")
            else:
                response_parts.append(f"{i}. {result['tool_id']}: Failed - {result.get('error')}")
        
        return "\n".join(response_parts)
    
    def _format_single_result(self, tool_id: str, data: Dict[str, Any]) -> str:
        """Format a single tool execution result."""
        if "invoice" in tool_id:
            # Extract the actual PayPal invoice ID from response
            invoice_id = data.get('id', data.get('invoice_id', 'created'))
            invoice_number = data.get('detail', {}).get('invoice_number', '')
            
            # Extract amount - PayPal invoices have nested structure
            amount = 0
            if 'amount' in data:
                if isinstance(data['amount'], dict):
                    # PayPal invoice response: {'currency_code': 'USD', 'value': '250.00', 'breakdown': {...}}
                    amount = data['amount'].get('value', 0)
                else:
                    amount = data['amount']
            # Fallback: calculate from items
            elif 'items' in data and len(data['items']) > 0:
                try:
                    item_total = sum(
                        float(item.get('unit_amount', {}).get('value', 0)) * float(item.get('quantity', 1))
                        for item in data['items']
                    )
                    amount = item_total
                except (ValueError, TypeError):
                    amount = 0
            
            # For create_invoice, brief conversational response
            if tool_id == "paypal_create_invoice":
                recipient = data.get('primary_recipients', [{}])[0].get('billing_info', {}).get('email_address', 'recipient')
                if invoice_id and invoice_id != 'created':
                    return f"Created ${amount} invoice for {recipient} (ID: {invoice_id})."
                return f"Invoice created for {recipient}."
            
            return f"Invoice {invoice_id} ({data.get('status', 'processed')})."
        elif "payment" in tool_id:
            payment_id = data.get('id', data.get('payment_id', 'processed'))
            
            # Extract amount - prefer _requested_amount (from create), then try response structure
            amount = 0
            if '_requested_amount' in data:
                # This is from our create_payment augmentation
                amount = data['_requested_amount']
            elif 'purchase_units' in data and len(data['purchase_units']) > 0:
                # From PayPal GET response
                amount_obj = data['purchase_units'][0].get('amount', {})
                amount = amount_obj.get('value', 0)
            elif 'amount' in data:
                if isinstance(data['amount'], dict):
                    amount = data['amount'].get('value', data['amount'].get('total', 0))
                else:
                    amount = data['amount']
            
            status = data.get('status', 'CREATED')
            
            if tool_id == "paypal_create_payment":
                return f"Payment created for ${amount} (ID: {payment_id})."
            
            return f"Payment {payment_id}: ${amount} ({status})."
        elif "subscription" in tool_id:
            return f"Subscription {data.get('id', data.get('subscription_id', 'created'))} is now {data.get('state', data.get('status', 'active'))}."
        elif "dispute" in tool_id:
            disputes = data.get("disputes", [])
            if disputes:
                return f"Found {len(disputes)} disputes: " + ", ".join([f"{d['dispute_id']} ({d['status']})" for d in disputes])
            return "No disputes found."
        elif "webhook" in tool_id:
            return f"Webhook {data.get('id', data.get('webhook_id', 'created'))} has been set up at {data.get('url', 'your endpoint')}."
        elif "order" in tool_id:
            order_id = data.get('id', data.get('order_id', 'created'))
            status = data.get('status', 'CREATED')
            
            # Extract amount from purchase_units
            amount = 0
            if '_requested_amount' in data:
                amount = data['_requested_amount']
            elif 'purchase_units' in data and len(data['purchase_units']) > 0:
                amount_obj = data['purchase_units'][0].get('amount', {})
                amount = amount_obj.get('value', 0)
            
            if tool_id == "paypal_create_order":
                return f"Order created for ${amount} (ID: {order_id}, Status: {status})."
            elif tool_id == "paypal_show_order_details":
                return f"Order {order_id}: ${amount} ({status})."
            elif tool_id == "paypal_capture_order":
                return f"Order {order_id} captured successfully (${amount})."
            else:
                return f"Order {order_id}: {status}."
        else:
            return f"{data.get('message', 'Operation completed successfully')}"
    
    def _format_error_response(self, errors: List[str]) -> str:
        """Format error messages."""
        return f"I encountered some issues:\n" + "\n".join([f"- {err}" for err in errors])
    
    def run(self, user_query: str, user_id: str, session_id: str) -> Dict[str, Any]:
        """
        Run the complete workflow for a user query.
        
        Args:
            user_query: User's natural language query
            user_id: Unique user identifier
            session_id: Session identifier
        
        Returns:
            Dictionary with response and metadata
        """
        print(f"\n{'='*80}\nWORKFLOW.RUN() CALLED\nQuery: {user_query}\nUser: {user_id}\n{'='*80}\n")
        logger.info("workflow_started", user_id=user_id, session_id=session_id)
        
        try:
            # Initialize state
            initial_state: AgentState = {
                "user_query": user_query,
                "user_id": user_id,
                "session_id": session_id,
                "is_memory_query": False,  # Will be set in prepare node
                "is_system_query": False,  # Will be set in prepare node
                "is_rag_query": False,  # Will be set in prepare node
                "retrieved_tools": [],
                "routing_metadata": None,
                "selected_category": None,
                "routing_confidence": 0.0,
                "execution_plan": None,
                "current_step": 0,
                "total_steps": 0,
                "step_results": [],
                "current_tool_id": None,
                "execution_context": {},
                "short_term_memory": "",
                "long_term_memory": "",
                "errors": [],
                "retry_count": 0,
                "max_retries": 3,
                "final_response": None,
                "success": False,
                "metadata": {}
            }
            
            print(f"\n{'='*80}\nINVOKING GRAPH...\n{'='*80}\n")
            
            # Run workflow
            final_state = self.graph.invoke(initial_state)
            
            print(f"\n{'='*80}\nGRAPH RETURNED\nType: {type(final_state)}\nIs None: {final_state is None}\n{'='*80}\n")
            
            if final_state is None:
                logger.error("GRAPH_RETURNED_NONE", query=user_query)
                return {
                    "response": "I encountered an internal error. Please try again.",
                    "success": False,
                    "metadata": {"error": "graph_returned_none"},
                    "session_id": session_id
                }
            
            logger.info("workflow_completed", success=final_state.get("success"))
            
            # Merge state metadata with computed metadata
            response_metadata = {
                "category": final_state.get("selected_category"),
                "tools_used": [r["tool_id"] for r in final_state["step_results"]],
                "steps_executed": len(final_state["step_results"]),
                "routing_confidence": final_state["routing_confidence"],
            }
            
            # Add workflow path and other metadata from state
            if "workflow_path" in final_state.get("metadata", {}):
                response_metadata["workflow_path"] = final_state["metadata"]["workflow_path"]
                response_metadata["nodes_visited"] = final_state["metadata"].get("nodes_visited", 0)
            else:
                # For action queries, compute path
                if final_state["step_results"]:
                    response_metadata["workflow_path"] = ["prepare", "route", "plan", "execute", "synthesize"]
                    response_metadata["nodes_visited"] = 5
            
            response_metadata["query_type"] = final_state.get("metadata", {}).get("query_type", "action")
            
            return {
                "response": final_state["final_response"],
                "success": final_state["success"],
                "metadata": response_metadata,
                "session_id": session_id
            }
        
        except Exception as e:
            logger.error("WORKFLOW_RUN_CRASHED", error=str(e), query=user_query)
            print(f"\n{'='*80}\nWORKFLOW CRASHED\nError: {e}\n{'='*80}\n")
            import traceback
            traceback.print_exc()
            
            return {
                "response": f"I encountered an error: {str(e)}",
                "success": False,
                "metadata": {"error": "workflow_crash"},
                "session_id": session_id
            }

