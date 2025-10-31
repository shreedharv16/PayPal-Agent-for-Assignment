"""
LLM Provider Abstraction Layer
Supports Azure OpenAI, OpenAI, Gemini, and easy extension to other providers.
"""
from typing import List, Dict, Any, Optional
from abc import ABC, abstractmethod
import os

import google.generativeai as genai
from langchain_openai import AzureChatOpenAI, ChatOpenAI
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_google_genai import ChatGoogleGenerativeAI

from src.config import settings


class LLMProvider(ABC):
    """Abstract base class for LLM providers."""
    
    @abstractmethod
    def get_llm(self, temperature: float = 0.0, **kwargs) -> BaseChatModel:
        """Get LLM instance for chat completions."""
        pass
    
    @abstractmethod
    def get_name(self) -> str:
        """Get provider name."""
        pass


class AzureOpenAIProvider(LLMProvider):
    """Azure OpenAI provider implementation."""
    
    def __init__(self):
        self.api_key = settings.azure_openai_api_key
        self.endpoint = settings.azure_openai_endpoint
        self.deployment = settings.azure_openai_deployment
        self.api_version = settings.azure_openai_api_version
    
    def get_llm(self, temperature: float = 0.0, **kwargs) -> BaseChatModel:
        """Get Azure OpenAI chat model."""
        return AzureChatOpenAI(
            azure_endpoint=self.endpoint,
            api_key=self.api_key,
            azure_deployment=self.deployment,
            api_version=self.api_version,
            temperature=temperature,
            **kwargs
        )
    
    def get_name(self) -> str:
        return "azure_openai"


class OpenAIProvider(LLMProvider):
    """OpenAI provider implementation."""

    def __init__(self):
        self.api_key = settings.openai_api_key

    def get_llm(self, temperature: float = 0.0, **kwargs) -> BaseChatModel:
        """Get OpenAI chat model."""
        return ChatOpenAI(
            api_key=self.api_key,
            temperature=temperature,
            model="gpt-4",
            **kwargs
        )

    def get_name(self) -> str:
        return "openai"


class GeminiProvider(LLMProvider):
    """Google Gemini provider implementation."""

    def __init__(self):
        self.api_key = settings.gemini_api_key
        self.model_name = settings.gemini_model

    def get_llm(self, temperature: float = 0.0, **kwargs) -> BaseChatModel:
        """Get Gemini chat model."""
        return ChatGoogleGenerativeAI(
            api_key=self.api_key,
            model=self.model_name,
            temperature=temperature,
            **kwargs
        )

    def get_name(self) -> str:
        return "gemini"


def get_llm_provider() -> LLMProvider:
    """
    Factory function to get the appropriate LLM provider based on configuration.

    Returns:
        LLMProvider instance based on settings.llm_provider

    Raises:
        ValueError: If provider is not supported
    """
    provider = settings.llm_provider.lower()

    if provider == "azure":
        return AzureOpenAIProvider()
    elif provider == "openai":
        return OpenAIProvider()
    elif provider == "gemini":
        return GeminiProvider()
    else:
        raise ValueError(f"Unsupported LLM provider: {provider}")


# Convenience function to get LLM directly
def get_llm(temperature: float = 0.0, **kwargs) -> BaseChatModel:
    """
    Get LLM instance from configured provider.
    
    Args:
        temperature: Sampling temperature (0.0 = deterministic)
        **kwargs: Additional arguments to pass to the LLM
    
    Returns:
        BaseChatModel instance
    """
    provider = get_llm_provider()
    return provider.get_llm(temperature=temperature, **kwargs)

