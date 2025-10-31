"""
RAG (Retrieval-Augmented Generation) Pipeline Tool
Answers questions about PayPal API documentation.
"""
from typing import List, Optional
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from src.config import settings
from src.llm.embeddings import get_embedding_provider
from src.llm.provider import get_llm
from src.utils.logger import get_logger

logger = get_logger(__name__)


class RAGTool:
    """
    RAG Pipeline for answering documentation questions.
    
    For this assignment, we'll provide a simple implementation.
    In production, you'd ingest actual PayPal documentation.
    """
    
    def __init__(self):
        """Initialize RAG pipeline."""
        self.qdrant_client = QdrantClient(
            url=settings.qdrant_url,
            api_key=settings.qdrant_api_key,
        )
        self.collection_name = settings.docs_collection
        self.embedding_provider = get_embedding_provider()
        self.llm = get_llm(temperature=0.2)
        
        self._ensure_collection_exists()
        self._load_sample_docs()
        
        logger.info("rag_tool_initialized")
    
    def _ensure_collection_exists(self):
        """Create docs collection if it doesn't exist."""
        try:
            collections = self.qdrant_client.get_collections().collections
            if not any(c.name == self.collection_name for c in collections):
                logger.info("creating_docs_collection")
                self.qdrant_client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=VectorParams(
                        size=settings.vector_dimension,
                        distance=Distance.COSINE
                    )
                )
        except Exception as e:
            logger.error("error_creating_docs_collection", error=str(e))
    
    def _load_sample_docs(self):
        """Load sample documentation for demonstration."""
        # For the assignment, we'll add a few sample docs
        # In production, you'd scrape/import actual PayPal docs
        
        sample_docs = [
            {
                "title": "PayPal Invoice API Overview",
                "content": "The PayPal Invoice API allows you to create, send, and manage invoices. "
                           "You can create draft invoices with the POST /v2/invoicing/invoices endpoint, "
                           "then send them to recipients using the /send endpoint. Invoices support line items, "
                           "discounts, and multiple currencies."
            },
            {
                "title": "Payment Capture vs Authorization",
                "content": "PayPal supports two-step payment processing. Authorization reserves funds "
                           "without capturing them immediately. Use POST /v2/payments/authorizations to authorize, "
                           "then POST /v2/payments/authorizations/{id}/capture to capture later. "
                           "This is useful for order fulfillment scenarios."
            },
            {
                "title": "Handling Refunds",
                "content": "To refund a payment, use POST /v2/payments/captures/{capture_id}/refund. "
                           "You can issue full or partial refunds. Include an amount parameter for partial refunds. "
                           "Refunds typically process within 5-7 business days."
            },
            {
                "title": "PayPal Webhook Setup",
                "content": "Webhooks notify your application of PayPal events in real-time. "
                           "Create webhooks using POST /v1/notifications/webhooks with your callback URL "
                           "and desired event types. Always verify webhook signatures to ensure authenticity."
            },
            {
                "title": "Dispute Resolution",
                "content": "When disputes occur, retrieve them using GET /v1/customer/disputes. "
                           "You can filter by status (OPEN, WAITING_FOR_SELLER_RESPONSE, RESOLVED). "
                           "Upload evidence via the disputes API to support your case."
            }
        ]
        
        try:
            # Check if docs already loaded
            collection_info = self.qdrant_client.get_collection(self.collection_name)
            if collection_info.points_count > 0:
                logger.info("docs_already_loaded", count=collection_info.points_count)
                return
            
            # Add sample docs
            from qdrant_client.models import PointStruct
            import uuid
            
            points = []
            for doc in sample_docs:
                text = f"{doc['title']}. {doc['content']}"
                embedding = self.embedding_provider.embed_text(text)
                
                points.append(PointStruct(
                    id=str(uuid.uuid4()),
                    vector=embedding,
                    payload=doc
                ))
            
            self.qdrant_client.upsert(
                collection_name=self.collection_name,
                points=points
            )
            
            logger.info("sample_docs_loaded", count=len(sample_docs))
        
        except Exception as e:
            logger.error("error_loading_docs", error=str(e))
    
    def query(self, question: str, top_k: int = 3) -> str:
        """
        Answer a question using RAG.
        
        Args:
            question: User's question
            top_k: Number of document chunks to retrieve
        
        Returns:
            Natural language answer
        """
        try:
            logger.info("rag_query", question=question[:100])
            
            # Step 1: Retrieve relevant documents
            query_embedding = self.embedding_provider.embed_text(question)
            
            results = self.qdrant_client.search(
                collection_name=self.collection_name,
                query_vector=query_embedding,
                limit=top_k
            )
            
            if not results:
                return "I don't have information about that in the documentation. Please try rephrasing your question."
            
            # Step 2: Build context from retrieved docs
            context_parts = []
            for result in results:
                payload = result.payload
                context_parts.append(f"{payload['title']}: {payload['content']}")
            
            context = "\n\n".join(context_parts)
            
            # Step 3: Generate answer using LLM
            prompt = ChatPromptTemplate.from_messages([
                ("system", "You are a helpful PayPal API documentation assistant. "
                          "Answer the user's question based on the provided documentation context. "
                          "If the context doesn't contain relevant information, say so."),
                ("user", f"Context:\n{context}\n\nQuestion: {question}")
            ])
            
            chain = prompt | self.llm | StrOutputParser()
            answer = chain.invoke({})
            
            logger.info("rag_answer_generated")
            
            return answer
        
        except Exception as e:
            logger.error("rag_query_error", error=str(e))
            return f"I encountered an error while searching the documentation: {str(e)}"

