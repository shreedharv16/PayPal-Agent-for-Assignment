"""
Base classes for tool definitions.
Each PayPal API endpoint is represented as a tool.
"""
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
from enum import Enum


class ParameterType(str, Enum):
    """Supported parameter types."""
    STRING = "string"
    NUMBER = "number"
    INTEGER = "integer"
    BOOLEAN = "boolean"
    OBJECT = "object"
    ARRAY = "array"


class ToolParameter(BaseModel):
    """Definition of a tool parameter."""
    name: str = Field(..., description="Parameter name")
    type: ParameterType = Field(..., description="Parameter type")
    description: str = Field(..., description="Human-readable description")
    required: bool = Field(default=False, description="Whether parameter is required")
    default: Optional[Any] = Field(default=None, description="Default value")
    enum: Optional[List[str]] = Field(default=None, description="Allowed values (if enum)")
    example: Optional[Any] = Field(default=None, description="Example value")
    
    class Config:
        use_enum_values = True


class ToolDefinition(BaseModel):
    """
    Complete definition of a tool (PayPal API endpoint).
    This is what gets stored in the tool registry.
    """
    tool_id: str = Field(..., description="Unique tool identifier (e.g., 'paypal_create_invoice')")
    name: str = Field(..., description="Human-readable tool name")
    description: str = Field(..., description="Detailed description of what the tool does")
    category: str = Field(..., description="Main category (e.g., 'Payments', 'Invoicing')")
    subcategory: Optional[str] = Field(default=None, description="Subcategory for finer grouping")
    
    # API details
    http_method: str = Field(..., description="HTTP method (GET, POST, PUT, DELETE, PATCH)")
    endpoint: str = Field(..., description="API endpoint path (e.g., '/v2/invoicing/invoices')")
    parameters: List[ToolParameter] = Field(default_factory=list, description="Tool parameters")
    
    # Metadata for routing
    tags: List[str] = Field(default_factory=list, description="Tags for semantic search")
    examples: List[str] = Field(
        default_factory=list,
        description="Example user queries that would use this tool"
    )
    
    # Operational metadata
    requires_auth: bool = Field(default=True, description="Whether authentication is required")
    rate_limit: Optional[int] = Field(default=None, description="Rate limit (requests per minute)")
    estimated_latency_ms: Optional[int] = Field(default=None, description="Estimated latency")
    
    # Vector embedding (populated during registration)
    embedding: Optional[List[float]] = Field(default=None, exclude=True)
    
    class Config:
        use_enum_values = True
    
    def to_search_text(self) -> str:
        """
        Generate text representation for embedding generation.
        Combines name, description, category, and tags.
        """
        parts = [
            f"Tool: {self.name}",
            f"Category: {self.category}",
            f"Description: {self.description}",
            f"Tags: {', '.join(self.tags)}"
        ]
        
        if self.examples:
            parts.append(f"Examples: {' '.join(self.examples)}")
        
        return ". ".join(parts)
    
    def to_llm_description(self) -> str:
        """
        Generate concise description for LLM context.
        Used when presenting tools to the agent.
        """
        param_desc = ", ".join([
            f"{p.name} ({p.type}{'*' if p.required else ''})"
            for p in self.parameters[:5]  # Show first 5 params
        ])
        
        if len(self.parameters) > 5:
            param_desc += f" +{len(self.parameters) - 5} more"
        
        return f"{self.name}: {self.description} [Params: {param_desc}]"


class ToolExecutionResult(BaseModel):
    """Result of tool execution."""
    success: bool = Field(..., description="Whether execution succeeded")
    tool_id: str = Field(..., description="Tool that was executed")
    result: Optional[Dict[str, Any]] = Field(default=None, description="Execution result data")
    error: Optional[str] = Field(default=None, description="Error message if failed")
    metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Execution metadata (latency, retries, etc.)"
    )

