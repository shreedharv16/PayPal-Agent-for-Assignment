"""
Configuration management for the PayPal Agent system.
Loads environment variables and provides centralized configuration.
"""
import os
from typing import Literal
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # LLM Provider
    llm_provider: Literal["azure", "openai", "anthropic", "gemini"] = Field(
        default="gemini",
        alias="LLM_PROVIDER"
    )
    
    # Azure OpenAI
    azure_openai_api_key: str = Field(default="", alias="AZURE_OPENAI_API_KEY")
    azure_openai_endpoint: str = Field(
        default="https://ots-openai.openai.azure.com",
        alias="AZURE_OPENAI_ENDPOINT"
    )
    azure_openai_deployment: str = Field(default="gpt-4o", alias="AZURE_OPENAI_DEPLOYMENT")
    azure_openai_api_version: str = Field(
        default="2024-08-01-preview",
        alias="AZURE_OPENAI_API_VERSION"
    )
    azure_openai_embedding_deployment: str = Field(
        default="text-embedding-ada-002",
        alias="AZURE_OPENAI_EMBEDDING_DEPLOYMENT"
    )
    
    # OpenAI (fallback)
    openai_api_key: str = Field(default="", alias="OPENAI_API_KEY")

    # Google Gemini
    gemini_api_key: str = Field(default="", alias="GEMINI_API_KEY")
    gemini_model: str = Field(default="gemini-2.5-pro", alias="GEMINI_MODEL")
    gemini_embedding_model: str = Field(default="text-embedding-004", alias="GEMINI_EMBEDDING_MODEL")
    
    # Qdrant
    qdrant_url: str = Field(
        default="http://localhost:6333",
        alias="QDRANT_URL"
    )
    qdrant_api_key: str = Field(default="", alias="QDRANT_API_KEY")
    
    # LangSmith
    langchain_tracing_v2: bool = Field(default=True, alias="LANGCHAIN_TRACING_V2")
    langchain_api_key: str = Field(default="", alias="LANGCHAIN_API_KEY")
    langchain_project: str = Field(default="paypal-agent", alias="LANGCHAIN_PROJECT")
    
    # PayPal API
    paypal_client_id: str = Field(default="", alias="PAYPAL_CLIENT_ID")
    paypal_client_secret: str = Field(default="", alias="PAYPAL_CLIENT_SECRET")
    paypal_mode: Literal["sandbox", "live"] = Field(default="sandbox", alias="PAYPAL_MODE")
    
    # Application
    environment: Literal["development", "staging", "production"] = Field(
        default="development",
        alias="ENVIRONMENT"
    )
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    max_retries: int = Field(default=3, alias="MAX_RETRIES")
    request_timeout: int = Field(default=30, alias="REQUEST_TIMEOUT")
    vector_dimension: int = Field(default=768, alias="VECTOR_DIMENSION")
    
    # Qdrant Collections
    tool_registry_collection: str = "tool_registry"
    memory_collection: str = "agent_memory"
    docs_collection: str = "paypal_docs"
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# Global settings instance
settings = Settings()


# Configure LangSmith environment variables
if settings.langchain_tracing_v2 and settings.langchain_api_key:
    os.environ["LANGCHAIN_TRACING_V2"] = "true"
    os.environ["LANGCHAIN_API_KEY"] = settings.langchain_api_key
    os.environ["LANGCHAIN_PROJECT"] = settings.langchain_project

