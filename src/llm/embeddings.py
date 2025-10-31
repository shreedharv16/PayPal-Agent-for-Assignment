"""
Embedding Provider for generating vector embeddings.
Supports Azure OpenAI, OpenAI, and Google Gemini embeddings.
"""
from typing import List
from abc import ABC, abstractmethod

import google.generativeai as genai
from langchain_openai import AzureOpenAIEmbeddings, OpenAIEmbeddings
from langchain_core.embeddings import Embeddings

from src.config import settings


class EmbeddingProvider(ABC):
    """Abstract base class for embedding providers."""
    
    @abstractmethod
    def get_embeddings(self) -> Embeddings:
        """Get embeddings instance."""
        pass
    
    @abstractmethod
    def embed_text(self, text: str) -> List[float]:
        """Embed a single text string."""
        pass
    
    @abstractmethod
    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """Embed multiple text strings."""
        pass


class AzureEmbeddingProvider(EmbeddingProvider):
    """Azure OpenAI embedding provider."""
    
    def __init__(self):
        self.embeddings = AzureOpenAIEmbeddings(
            azure_endpoint=settings.azure_openai_endpoint,
            api_key=settings.azure_openai_api_key,
            azure_deployment=settings.azure_openai_embedding_deployment,
            api_version=settings.azure_openai_api_version,
        )
    
    def get_embeddings(self) -> Embeddings:
        return self.embeddings
    
    def embed_text(self, text: str) -> List[float]:
        """Embed a single text."""
        return self.embeddings.embed_query(text)
    
    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """Embed multiple texts."""
        return self.embeddings.embed_documents(texts)


class OpenAIEmbeddingProvider(EmbeddingProvider):
    """OpenAI embedding provider."""

    def __init__(self):
        self.embeddings = OpenAIEmbeddings(
            api_key=settings.openai_api_key,
            model="text-embedding-ada-002"
        )

    def get_embeddings(self) -> Embeddings:
        return self.embeddings

    def embed_text(self, text: str) -> List[float]:
        """Embed a single text."""
        return self.embeddings.embed_query(text)

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """Embed multiple texts."""
        return self.embeddings.embed_documents(texts)


class GeminiEmbeddingProvider(EmbeddingProvider):
    """Google Gemini embedding provider."""

    def __init__(self):
        genai.configure(api_key=settings.gemini_api_key)
        self.model_name = settings.gemini_embedding_model

    def get_embeddings(self) -> Embeddings:
        # Gemini doesn't have a LangChain wrapper, so we'll return None
        # and use direct API calls in embed_text/embed_texts
        return None

    def embed_text(self, text: str) -> List[float]:
        """Embed a single text using Gemini."""
        result = genai.embed_content(
            model=f"models/{self.model_name}",
            content=text,
            task_type="retrieval_document"
        )
        return result['embedding']

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """Embed multiple texts using Gemini."""
        embeddings = []
        for text in texts:
            result = genai.embed_content(
                model=f"models/{self.model_name}",
                content=text,
                task_type="retrieval_document"
            )
            embeddings.append(result['embedding'])
        return embeddings


def get_embedding_provider() -> EmbeddingProvider:
    """
    Factory function to get the appropriate embedding provider.

    Returns:
        EmbeddingProvider instance based on settings.llm_provider
    """
    provider = settings.llm_provider.lower()

    if provider == "azure":
        return AzureEmbeddingProvider()
    elif provider == "openai":
        return OpenAIEmbeddingProvider()
    elif provider == "gemini":
        return GeminiEmbeddingProvider()
    else:
        raise ValueError(f"Unsupported embedding provider: {provider}")

