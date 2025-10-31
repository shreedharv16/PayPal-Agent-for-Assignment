"""
Pydantic models for API requests and responses.
"""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any


class ChatRequest(BaseModel):
    """Request model for chat endpoint."""
    message: str = Field(..., description="User's message", min_length=1)
    user_id: str = Field(default="default_user", description="User identifier")
    session_id: Optional[str] = Field(default=None, description="Session identifier")


class ChatResponse(BaseModel):
    """Response model for chat endpoint."""
    response: str = Field(..., description="Assistant's response")
    success: bool = Field(..., description="Whether request was successful")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Execution metadata")
    session_id: str = Field(..., description="Session identifier")


class SystemStatusResponse(BaseModel):
    """Response model for system status."""
    status: str
    total_tools: int
    categories: int
    category_list: List[str]


class ErrorResponse(BaseModel):
    """Error response model."""
    error: str
    detail: Optional[str] = None

