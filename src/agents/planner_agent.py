"""
Planner Agent using DSPy for multi-step task decomposition.
Breaks complex queries into sequential API calls.
"""
import dspy
import json
from typing import List, Dict, Any
from src.utils.logger import get_logger

logger = get_logger(__name__)


# DSPy Signature for Planning
class TaskPlannerSignature(dspy.Signature):
    """Analyze user request and create execution plan. CRITICAL: Most requests need ONLY 1 STEP. Use multiple steps ONLY if explicitly requested (e.g. 'create and send')."""
    
    query = dspy.InputField(desc="User's request")
    available_tools = dspy.InputField(desc="JSON list of available tools with descriptions")
    memory_context = dspy.InputField(desc="Relevant context from memory")
    
    reasoning = dspy.OutputField(desc="Brief reasoning. For single actions like 'create invoice', use ONLY 1 step. Multiple steps ONLY for compound requests like 'create and send'.")
    execution_plan = dspy.OutputField(
        desc="JSON array: [{step: int, tool_id: str, description: str, depends_on: [int]}]. IMPORTANT: Return EXACTLY 1 step for simple requests. NEVER duplicate the same tool_id multiple times."
    )
    needs_clarification = dspy.OutputField(
        desc="'yes' if user input is ambiguous and needs clarification, 'no' otherwise"
    )


class PlannerAgent:
    """
    Plans execution strategy for user queries.
    Determines if single or multiple API calls are needed.
    """
    
    def __init__(self, llm: dspy.LM):
        """
        Initialize the planner agent.
        
        Args:
            llm: DSPy LM instance
        """
        self.llm = llm
        dspy.settings.configure(lm=self.llm)
        
        # Create DSPy module with chain-of-thought
        self.planner_module = dspy.ChainOfThought(TaskPlannerSignature)
        
        logger.info("planner_agent_initialized")
    
    def plan(
        self,
        query: str,
        available_tools: List[Dict[str, Any]],
        memory_context: str = ""
    ) -> Dict[str, Any]:
        """
        Create an execution plan for the user query.
        
        Args:
            query: User's natural language query
            available_tools: List of relevant tools from router
            memory_context: Relevant memory context
        
        Returns:
            Planning result with execution steps
        """
        try:
            logger.info("planning_query", query=query[:100])
            
            if not available_tools:
                return {
                    "success": False,
                    "error": "No tools available for planning",
                    "steps": []
                }
            
            # Format tools for LLM
            tools_description = self._format_tools_for_llm(available_tools)
            
            # Run planner
            result = self.planner_module(
                query=query,
                available_tools=tools_description,
                memory_context=memory_context or "No relevant past context"
            )
            
            # Parse execution plan
            logger.info("raw_execution_plan", plan=result.execution_plan[:200] if result.execution_plan else "empty")
            steps = self._parse_execution_plan(result.execution_plan, available_tools)
            logger.info("parsed_steps_before_dedup", count=len(steps), 
                       tool_ids=[s.get("tool_id") for s in steps])
            
            # AGGRESSIVE DEDUPLICATION: Remove ALL duplicate tool executions
            steps = self._deduplicate_steps(steps)
            logger.info("parsed_steps_after_dedup", count=len(steps),
                       tool_ids=[s.get("tool_id") for s in steps])
            
            # FORCE SINGLE STEP: Detect simple queries and force to 1 step
            simple_keywords = ["create", "send", "show", "get", "list", "cancel", "refund", "capture", "make", "process"]
            query_lower = query.lower()
            is_compound_request = any(connector in query_lower for connector in [" and ", " then ", " after ", "first", "next", ","])
            
            # If not a compound request and has multiple steps, force to 1
            if not is_compound_request:
                if len(steps) > 1:
                    # Check if query contains only single action
                    action_count = sum(1 for keyword in simple_keywords if keyword in query_lower)
                    if action_count <= 1:
                        logger.warning("forcing_single_step_for_simple_query", 
                                      original_steps=len(steps), 
                                      query=query[:50],
                                      reason="single_action_detected")
                        steps = steps[:1]
            
            # ABSOLUTE HARD LIMIT: Max 1 step unless explicitly compound
            if len(steps) > 1 and not is_compound_request:
                logger.warning("hard_limiting_to_single_step",
                              original_steps=len(steps),
                              query=query[:50],
                              reason="no_compound_indicators")
                steps = steps[:1]
            
            # Safety: Max 3 steps even for compound requests
            if len(steps) > 3:
                logger.warning("too_many_steps_limiting", original=len(steps), limited=3)
                steps = steps[:3]
            
            # Fallback: if no valid steps, use the first available tool
            if not steps or not any(step.get("tool_id") for step in steps):
                logger.warning("planning_fallback", using_first_tool=available_tools[0]["tool_id"])
                steps = [{
                    "step": 1,
                    "tool_id": available_tools[0]["tool_id"],
                    "description": f"Execute {available_tools[0]['name']}",
                    "depends_on": []
                }]
            
            needs_clarification = result.needs_clarification.lower().strip() == "yes"
            
            plan = {
                "success": True,
                "reasoning": result.reasoning,
                "steps": steps,
                "needs_clarification": needs_clarification,
                "is_multi_step": len(steps) > 1
            }
            
            logger.info(
                "planning_completed",
                num_steps=len(steps),
                multi_step=len(steps) > 1
            )
            
            return plan
        
        except Exception as e:
            logger.error("planning_error", error=str(e))
            # Fallback to using first tool
            if available_tools:
                return {
                    "success": True,
                    "reasoning": "Fallback to direct execution",
                    "steps": [{
                        "step": 1,
                        "tool_id": available_tools[0]["tool_id"],
                        "description": f"Execute {available_tools[0]['name']}",
                        "depends_on": []
                    }],
                    "needs_clarification": False,
                    "is_multi_step": False
                }
            return {
                "success": False,
                "error": f"Planning failed: {str(e)}",
                "steps": []
            }
    
    def _format_tools_for_llm(self, tools: List[Dict[str, Any]]) -> str:
        """Format tools as concise JSON for LLM."""
        formatted_tools = []
        for tool in tools:
            formatted_tools.append({
                "tool_id": tool["tool_id"],
                "name": tool["name"],
                "description": tool["description"],
                "parameters": [
                    {
                        "name": p["name"],
                        "type": p["type"],
                        "required": p["required"]
                    }
                    for p in tool.get("parameters", [])[:3]  # Show first 3 params
                ]
            })
        return json.dumps(formatted_tools, indent=2)
    
    def _deduplicate_steps(self, steps: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Remove ALL duplicate steps with the same tool_id.
        Keeps only the first occurrence.
        This prevents LLM from creating multiple identical steps.
        """
        if not steps:
            return steps
        
        seen_tool_ids = set()
        deduplicated = []
        
        for step in steps:
            tool_id = step.get("tool_id")
            # Only add if we haven't seen this tool_id before
            if tool_id not in seen_tool_ids:
                deduplicated.append(step)
                seen_tool_ids.add(tool_id)
            else:
                logger.info("skipping_duplicate_tool", tool_id=tool_id, step=step.get("step"))
        
        if len(steps) != len(deduplicated):
            logger.warning("removed_duplicate_steps", 
                          original_count=len(steps), 
                          deduplicated_count=len(deduplicated),
                          removed=len(steps) - len(deduplicated))
        
        return deduplicated
    
    def _parse_execution_plan(self, plan_str: str, available_tools: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Parse execution plan from LLM output.
        Handles both JSON and natural language descriptions.
        """
        try:
            # Try parsing as JSON first
            if "[" in plan_str and "]" in plan_str:
                # Extract JSON array
                start = plan_str.index("[")
                end = plan_str.rindex("]") + 1
                json_str = plan_str[start:end]
                steps = json.loads(json_str)
                
                # Validate and normalize
                normalized_steps = []
                for step in steps:
                    tool_id = step.get("tool_id", "")
                    
                    # If tool_id is empty or invalid, try to match from available tools
                    if not tool_id or tool_id == "none" or tool_id == "null":
                        # Try to find matching tool by description
                        description = step.get("description", "").lower()
                        for tool in available_tools:
                            if any(keyword in description for keyword in [tool["tool_id"].lower(), tool["name"].lower()]):
                                tool_id = tool["tool_id"]
                                break
                        
                        # If still no match, use first available tool
                        if not tool_id or tool_id in ["none", "null", ""]:
                            tool_id = available_tools[0]["tool_id"] if available_tools else "unknown"
                    
                    normalized_steps.append({
                        "step": step.get("step", len(normalized_steps) + 1),
                        "tool_id": tool_id,
                        "description": step.get("description", ""),
                        "depends_on": step.get("depends_on", [])
                    })
                return normalized_steps
            
            # Fallback: Create single step with first available tool
            return [{
                "step": 1,
                "tool_id": available_tools[0]["tool_id"] if available_tools else "unknown",
                "description": plan_str[:200],
                "depends_on": []
            }]
        
        except Exception as e:
            logger.warning("plan_parsing_failed", error=str(e), plan_str=plan_str[:100])
            # Return single step with first available tool
            return [{
                "step": 1,
                "tool_id": available_tools[0]["tool_id"] if available_tools else "unknown",
                "description": "Execute based on available tools",
                "depends_on": []
            }]

