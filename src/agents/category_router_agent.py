"""
Category Router Agent - Level 1 of Hierarchical Routing
Routes user queries to appropriate API category (Orders, Payments, Invoicing, etc.)

This is the KEY to scalability:
- Instead of searching 1000 tools, first narrow down to 1 of ~10 categories
- Then search within that category (which has ~5-10 tools)
- LLM only ever sees max 10 options at each level
"""
import dspy
import json
from typing import Dict, Any, List
from src.utils.logger import get_logger

logger = get_logger(__name__)


# DSPy Signature for Category Classification
class CategoryClassifierSignature(dspy.Signature):
    """Classify user query into PayPal API category."""
    
    query = dspy.InputField(desc="User's natural language query")
    available_categories = dspy.InputField(desc="List of available PayPal API categories with descriptions")
    conversation_context = dspy.InputField(desc="Recent conversation for context")
    
    reasoning = dspy.OutputField(desc="Step-by-step reasoning about which category matches the query")
    selected_category = dspy.OutputField(desc="The selected category name (must be one from the list)")
    confidence = dspy.OutputField(desc="Confidence score (0-1) for the selection")
    is_ambiguous = dspy.OutputField(desc="'yes' if multiple categories could apply, 'no' otherwise")


class CategoryRouterAgent:
    """
    Level 1 Hierarchical Router - Selects API Category
    
    This dramatically improves scalability:
    - With flat search: LLM sees 100+ tools → confused
    - With hierarchy: LLM sees 8 categories → clear decision
    
    Example:
        Query: "Create an invoice for $100"
        → Selects: "Invoicing" (not Orders, Payments, etc.)
        → Then Tool Router searches only within Invoicing category
    """
    
    # PayPal API Categories with descriptions
    CATEGORIES = {
        "Orders": {
            "description": "Create and manage checkout orders. Use for creating purchase orders, capturing payments, authorizing funds.",
            "keywords": ["order", "purchase", "checkout", "buy", "cart"],
            "examples": [
                "Create an order for $100",
                "Capture order payment",
                "Show order details"
            ]
        },
        "Payments": {
            "description": "Manage payment authorizations, captures, and refunds. Use for processing payments, refunding customers, showing payment details.",
            "keywords": ["payment", "authorize", "capture", "refund", "pay"],
            "examples": [
                "Refund payment to customer",
                "Capture authorized payment",
                "Show payment details"
            ]
        },
        "Invoicing": {
            "description": "Create, send, and manage invoices. Use for billing customers, tracking invoice status, sending reminders.",
            "keywords": ["invoice", "bill", "billing", "statement"],
            "examples": [
                "Create invoice for $50",
                "Send invoice to customer",
                "List all invoices",
                "Cancel invoice"
            ]
        },
        "Subscriptions": {
            "description": "Manage subscription plans and recurring billing. Use for creating subscription plans, managing subscriber lifecycle.",
            "keywords": ["subscription", "recurring", "plan", "billing cycle", "monthly", "yearly"],
            "examples": [
                "Create monthly subscription plan",
                "Cancel customer subscription",
                "List subscription plans"
            ]
        },
        "Disputes": {
            "description": "Handle disputes, chargebacks, and claims. Use for viewing dispute details, responding to chargebacks, resolving claims.",
            "keywords": ["dispute", "chargeback", "claim", "refund dispute"],
            "examples": [
                "List open disputes",
                "Show dispute details",
                "Accept dispute claim"
            ]
        },
        "Payouts": {
            "description": "Create and manage batch payouts (mass payments). Use for sending money to multiple recipients.",
            "keywords": ["payout", "mass payment", "batch payment", "send money"],
            "examples": [
                "Create batch payout",
                "Send payment to vendors",
                "Show payout details"
            ]
        },
        "Transaction Search": {
            "description": "Search and filter transaction history. Use for finding past transactions, generating reports.",
            "keywords": ["transaction", "history", "search", "report", "sales volume"],
            "examples": [
                "Show transactions for October",
                "Search transaction history",
                "What was total sales last month"
            ]
        },
        "Webhooks": {
            "description": "Manage webhook event subscriptions. Use for setting up real-time notifications, managing webhook endpoints.",
            "keywords": ["webhook", "notification", "event", "callback", "alert"],
            "examples": [
                "Create webhook for payment events",
                "List webhooks",
                "Delete webhook"
            ]
        },
    }
    
    def __init__(self, llm: dspy.LM):
        """
        Initialize the category router.
        
        Args:
            llm: DSPy LM instance
        """
        self.llm = llm
        dspy.settings.configure(lm=self.llm)
        
        # Create DSPy module with chain-of-thought
        self.classifier = dspy.ChainOfThought(CategoryClassifierSignature)
        
        logger.info("category_router_initialized", num_categories=len(self.CATEGORIES))
    
    def route(
        self,
        query: str,
        conversation_context: str = ""
    ) -> Dict[str, Any]:
        """
        Route user query to appropriate PayPal API category.
        
        Args:
            query: User's natural language query
            conversation_context: Recent conversation for context
        
        Returns:
            Routing result with selected category and metadata
        """
        try:
            logger.info("category_routing", query=query[:100])
            
            # Format categories for LLM
            categories_description = self._format_categories_for_llm()
            
            # Run classifier
            result = self.classifier(
                query=query,
                available_categories=categories_description,
                conversation_context=conversation_context or "No prior context"
            )
            
            # Parse result
            selected_category = result.selected_category.strip()
            
            # Validate category
            if selected_category not in self.CATEGORIES:
                # Try to find closest match
                selected_category = self._find_closest_category(selected_category)
            
            # Parse confidence
            try:
                confidence = float(result.confidence)
            except (ValueError, TypeError):
                confidence = 0.8  # Default confidence
            
            is_ambiguous = result.is_ambiguous.lower().strip() == "yes"
            
            routing_result = {
                "success": True,
                "selected_category": selected_category,
                "confidence": confidence,
                "is_ambiguous": is_ambiguous,
                "reasoning": result.reasoning,
                "category_description": self.CATEGORIES[selected_category]["description"],
                "level": "category",  # Hierarchical level indicator
            }
            
            logger.info(
                "category_selected",
                category=selected_category,
                confidence=confidence,
                ambiguous=is_ambiguous
            )
            
            return routing_result
        
        except Exception as e:
            logger.error("category_routing_error", error=str(e))
            # Fallback to most general category
            return {
                "success": True,
                "selected_category": "Payments",  # Default fallback
                "confidence": 0.3,
                "is_ambiguous": True,
                "reasoning": f"Error occurred, defaulting to Payments: {str(e)}",
                "category_description": self.CATEGORIES["Payments"]["description"],
                "level": "category",
            }
    
    def _format_categories_for_llm(self) -> str:
        """Format categories as JSON for LLM."""
        formatted = []
        for category, info in self.CATEGORIES.items():
            formatted.append({
                "name": category,
                "description": info["description"],
                "keywords": info["keywords"],
                "examples": info["examples"][:2]  # Show 2 examples per category
            })
        return json.dumps(formatted, indent=2)
    
    def _find_closest_category(self, invalid_category: str) -> str:
        """
        Find closest matching category if LLM returns invalid name.
        
        Args:
            invalid_category: The invalid category name from LLM
        
        Returns:
            Closest valid category name
        """
        invalid_lower = invalid_category.lower()
        
        # Try exact substring match
        for category in self.CATEGORIES.keys():
            if invalid_lower in category.lower() or category.lower() in invalid_lower:
                logger.warning("category_name_corrected", from_name=invalid_category, to_name=category)
                return category
        
        # Try keyword match
        for category, info in self.CATEGORIES.items():
            if any(keyword in invalid_lower for keyword in info["keywords"]):
                logger.warning("category_matched_by_keyword", from_name=invalid_category, to_name=category)
                return category
        
        # Fallback to Payments (most general)
        logger.warning("category_fallback", invalid_name=invalid_category, fallback="Payments")
        return "Payments"
    
    def get_category_info(self, category: str) -> Dict[str, Any]:
        """Get detailed information about a category."""
        return self.CATEGORIES.get(category, {})
    
    def get_all_categories(self) -> List[str]:
        """Get list of all available categories."""
        return list(self.CATEGORIES.keys())

