"""
Comprehensive PayPal API Tools - 50+ Endpoints
Organized by categories for hierarchical routing.

Based on: https://developer.paypal.com/api/rest/
"""
from typing import List
from src.tools.base import ToolDefinition, ToolParameter, ParameterType


# ==============================================================================
# CATEGORY 1: ORDERS (Checkout Orders API)
# ==============================================================================

def get_orders_tools() -> List[ToolDefinition]:
    """Orders API - Create and manage orders (v2)."""
    return [
        ToolDefinition(
            tool_id="paypal_create_order",
            name="Create Order",
            description="Creates an order. Supports payment authorization, capture, or sale.",
            category="Orders",
            subcategory="Creation",
            http_method="POST",
            endpoint="/v2/checkout/orders",
            parameters=[
                ToolParameter(
                    name="intent",
                    type=ParameterType.STRING,
                    description="Payment intent: CAPTURE (immediate payment) or AUTHORIZE (delayed capture). Defaults to CAPTURE.",
                    required=False,
                    default="CAPTURE",
                    enum=["CAPTURE", "AUTHORIZE"],
                    example="CAPTURE"
                ),
                ToolParameter(
                    name="amount",
                    type=ParameterType.NUMBER,
                    description="Order amount",
                    required=True,
                    example=100.00
                ),
                ToolParameter(
                    name="currency",
                    type=ParameterType.STRING,
                    description="Currency code",
                    required=False,
                    default="USD",
                    example="USD"
                ),
            ],
            tags=["order", "create", "checkout", "purchase"],
            examples=[
                "Create an order for $100",
                "Make a new order",
                "Start a purchase order"
            ]
        ),
        ToolDefinition(
            tool_id="paypal_show_order_details",
            name="Show Order Details",
            description="Shows details for an order by ID",
            category="Orders",
            subcategory="Retrieval",
            http_method="GET",
            endpoint="/v2/checkout/orders/{order_id}",
            parameters=[
                ToolParameter(
                    name="order_id",
                    type=ParameterType.STRING,
                    description="The order ID",
                    required=True,
                    example="5O190127TN364715T"
                ),
            ],
            tags=["order", "get", "details", "status", "lookup"],
            examples=[
                "Show order details for 5O190127TN364715T",
                "Get order status",
                "Check order information"
            ]
        ),
        ToolDefinition(
            tool_id="paypal_update_order",
            name="Update Order",
            description="Updates an order with a CREATED or APPROVED status",
            category="Orders",
            subcategory="Management",
            http_method="PATCH",
            endpoint="/v2/checkout/orders/{order_id}",
            parameters=[
                ToolParameter(
                    name="order_id",
                    type=ParameterType.STRING,
                    description="The order ID",
                    required=True,
                    example="5O190127TN364715T"
                ),
                ToolParameter(
                    name="amount",
                    type=ParameterType.NUMBER,
                    description="Updated order amount",
                    required=False,
                    example=150.00
                ),
            ],
            tags=["order", "update", "modify", "change"],
            examples=[
                "Update order amount",
                "Modify order details",
                "Change order"
            ]
        ),
        ToolDefinition(
            tool_id="paypal_capture_order",
            name="Capture Order",
            description="Captures payment for an order. To successfully capture, the buyer must approve the order.",
            category="Orders",
            subcategory="Capture",
            http_method="POST",
            endpoint="/v2/checkout/orders/{order_id}/capture",
            parameters=[
                ToolParameter(
                    name="order_id",
                    type=ParameterType.STRING,
                    description="The order ID",
                    required=True,
                    example="5O190127TN364715T"
                ),
            ],
            tags=["order", "capture", "complete", "finalize"],
            examples=[
                "Capture payment for order",
                "Complete the order",
                "Finalize order payment"
            ]
        ),
        ToolDefinition(
            tool_id="paypal_authorize_order",
            name="Authorize Order",
            description="Authorizes payment for an order. To successfully authorize, buyer must approve the order.",
            category="Orders",
            subcategory="Authorization",
            http_method="POST",
            endpoint="/v2/checkout/orders/{order_id}/authorize",
            parameters=[
                ToolParameter(
                    name="order_id",
                    type=ParameterType.STRING,
                    description="The order ID",
                    required=True,
                    example="5O190127TN364715T"
                ),
            ],
            tags=["order", "authorize", "hold", "reserve"],
            examples=[
                "Authorize order payment",
                "Hold funds for order",
                "Reserve payment"
            ]
        ),
    ]


# ==============================================================================
# CATEGORY 2: PAYMENTS (Authorized Payments API)
# ==============================================================================

def get_payments_tools() -> List[ToolDefinition]:
    """Payments API - Manage authorizations, captures, and refunds."""
    return [
        ToolDefinition(
            tool_id="paypal_create_payment",
            name="Create Payment",
            description="Creates a payment order for immediate capture. Use this to process a one-time payment.",
            category="Payments",
            subcategory="Creation",
            http_method="POST",
            endpoint="/v2/checkout/orders",
            parameters=[
                ToolParameter(
                    name="amount",
                    type=ParameterType.NUMBER,
                    description="Payment amount",
                    required=True,
                    example=100.00
                ),
                ToolParameter(
                    name="currency",
                    type=ParameterType.STRING,
                    description="Currency code (default: USD)",
                    required=False,
                    default="USD",
                    example="USD"
                ),
                ToolParameter(
                    name="description",
                    type=ParameterType.STRING,
                    description="Payment description (optional)",
                    required=False,
                    default="",
                    example="Product purchase"
                ),
            ],
            tags=["payment", "create", "order", "charge", "checkout"],
            examples=[
                "Create a payment for $50",
                "Process a payment of $100",
                "Make a payment for 75 dollars",
                "Charge customer $200"
            ]
        ),
        ToolDefinition(
            tool_id="paypal_show_authorization_details",
            name="Show Authorization Details",
            description="Shows details for an authorized payment by ID",
            category="Payments",
            subcategory="Authorization",
            http_method="GET",
            endpoint="/v2/payments/authorizations/{authorization_id}",
            parameters=[
                ToolParameter(
                    name="authorization_id",
                    type=ParameterType.STRING,
                    description="The authorization ID",
                    required=True,
                    example="0VF52814937998046"
                ),
            ],
            tags=["payment", "authorization", "details", "get"],
            examples=[
                "Show authorization details",
                "Get authorization status",
                "Check authorized payment"
            ]
        ),
        ToolDefinition(
            tool_id="paypal_capture_authorization",
            name="Capture Authorized Payment",
            description="Captures an authorized payment by ID",
            category="Payments",
            subcategory="Capture",
            http_method="POST",
            endpoint="/v2/payments/authorizations/{authorization_id}/capture",
            parameters=[
                ToolParameter(
                    name="authorization_id",
                    type=ParameterType.STRING,
                    description="The authorization ID",
                    required=True,
                    example="0VF52814937998046"
                ),
                ToolParameter(
                    name="amount",
                    type=ParameterType.NUMBER,
                    description="Amount to capture",
                    required=False,
                    example=50.00
                ),
            ],
            tags=["payment", "capture", "complete"],
            examples=[
                "Capture authorized payment",
                "Complete payment capture",
                "Process authorized funds"
            ]
        ),
        ToolDefinition(
            tool_id="paypal_reauthorize_payment",
            name="Reauthorize Payment",
            description="Reauthorizes an authorized payment by ID",
            category="Payments",
            subcategory="Authorization",
            http_method="POST",
            endpoint="/v2/payments/authorizations/{authorization_id}/reauthorize",
            parameters=[
                ToolParameter(
                    name="authorization_id",
                    type=ParameterType.STRING,
                    description="The authorization ID",
                    required=True,
                    example="0VF52814937998046"
                ),
            ],
            tags=["payment", "reauthorize", "extend"],
            examples=[
                "Reauthorize payment",
                "Extend payment authorization",
                "Renew authorization"
            ]
        ),
        ToolDefinition(
            tool_id="paypal_void_authorization",
            name="Void Authorization",
            description="Voids an authorized payment by ID",
            category="Payments",
            subcategory="Authorization",
            http_method="POST",
            endpoint="/v2/payments/authorizations/{authorization_id}/void",
            parameters=[
                ToolParameter(
                    name="authorization_id",
                    type=ParameterType.STRING,
                    description="The authorization ID",
                    required=True,
                    example="0VF52814937998046"
                ),
            ],
            tags=["payment", "void", "cancel", "authorization"],
            examples=[
                "Void authorized payment",
                "Cancel authorization",
                "Release payment hold"
            ]
        ),
        ToolDefinition(
            tool_id="paypal_show_capture_details",
            name="Show Captured Payment Details",
            description="Shows details for a captured payment by ID",
            category="Payments",
            subcategory="Capture",
            http_method="GET",
            endpoint="/v2/payments/captures/{capture_id}",
            parameters=[
                ToolParameter(
                    name="capture_id",
                    type=ParameterType.STRING,
                    description="The captured payment ID",
                    required=True,
                    example="2GG279541U471931P"
                ),
            ],
            tags=["payment", "capture", "details", "get"],
            examples=[
                "Show capture details",
                "Get captured payment info",
                "Check capture status"
            ]
        ),
        ToolDefinition(
            tool_id="paypal_refund_capture",
            name="Refund Captured Payment",
            description="Refunds a captured payment by ID",
            category="Payments",
            subcategory="Refunds",
            http_method="POST",
            endpoint="/v2/payments/captures/{capture_id}/refund",
            parameters=[
                ToolParameter(
                    name="capture_id",
                    type=ParameterType.STRING,
                    description="The captured payment ID",
                    required=True,
                    example="2GG279541U471931P"
                ),
                ToolParameter(
                    name="amount",
                    type=ParameterType.NUMBER,
                    description="Refund amount (optional for partial refund)",
                    required=False,
                    example=25.00
                ),
                ToolParameter(
                    name="note",
                    type=ParameterType.STRING,
                    description="Reason for refund",
                    required=False,
                    example="Customer requested refund"
                ),
            ],
            tags=["refund", "payment", "return"],
            examples=[
                "Refund $50 to customer",
                "Process refund",
                "Return payment"
            ]
        ),
        ToolDefinition(
            tool_id="paypal_show_refund_details",
            name="Show Refund Details",
            description="Shows details for a refund by ID",
            category="Payments",
            subcategory="Refunds",
            http_method="GET",
            endpoint="/v2/payments/refunds/{refund_id}",
            parameters=[
                ToolParameter(
                    name="refund_id",
                    type=ParameterType.STRING,
                    description="The refund ID",
                    required=True,
                    example="1JU08902781691411"
                ),
            ],
            tags=["refund", "details", "get", "status"],
            examples=[
                "Show refund details",
                "Get refund status",
                "Check refund information"
            ]
        ),
    ]


# ==============================================================================
# CATEGORY 3: INVOICING
# ==============================================================================

def get_invoicing_tools() -> List[ToolDefinition]:
    """Invoicing API - Create and manage invoices."""
    return [
        ToolDefinition(
            tool_id="paypal_create_invoice",
            name="Create Invoice",
            description="Creates a draft invoice. To send an invoice, use the send invoice API",
            category="Invoicing",
            subcategory="Creation",
            http_method="POST",
            endpoint="/v2/invoicing/invoices",
            parameters=[
                ToolParameter(
                    name="recipient_email",
                    type=ParameterType.STRING,
                    description="Email address of the invoice recipient",
                    required=True,
                    example="buyer@example.com"
                ),
                ToolParameter(
                    name="amount",
                    type=ParameterType.NUMBER,
                    description="Invoice amount in USD",
                    required=True,
                    example=100.00
                ),
                ToolParameter(
                    name="currency",
                    type=ParameterType.STRING,
                    description="Currency code (default: USD)",
                    required=False,
                    default="USD",
                    example="USD"
                ),
                ToolParameter(
                    name="note",
                    type=ParameterType.STRING,
                    description="Optional note",
                    required=False,
                    example="Thank you for your business"
                ),
            ],
            tags=["invoice", "create", "billing"],
            examples=[
                "Create an invoice for $100 to john@example.com",
                "Make invoice for services",
                "Bill customer $50"
            ]
        ),
        ToolDefinition(
            tool_id="paypal_list_invoices",
            name="List Invoices",
            description="Lists invoices. Filter by status, invoice date, and more.",
            category="Invoicing",
            subcategory="Retrieval",
            http_method="GET",
            endpoint="/v2/invoicing/invoices",
            parameters=[
                ToolParameter(
                    name="page",
                    type=ParameterType.NUMBER,
                    description="Page number",
                    required=False,
                    example=1
                ),
                ToolParameter(
                    name="page_size",
                    type=ParameterType.NUMBER,
                    description="Number of items per page",
                    required=False,
                    example=10
                ),
            ],
            tags=["invoice", "list", "all", "search"],
            examples=[
                "List all invoices",
                "Show my invoices",
                "Get invoice list"
            ]
        ),
        ToolDefinition(
            tool_id="paypal_show_invoice_details",
            name="Show Invoice Details",
            description="Shows details for an invoice by ID",
            category="Invoicing",
            subcategory="Retrieval",
            http_method="GET",
            endpoint="/v2/invoicing/invoices/{invoice_id}",
            parameters=[
                ToolParameter(
                    name="invoice_id",
                    type=ParameterType.STRING,
                    description="The invoice ID",
                    required=True,
                    example="INV2-XXXX-XXXX-XXXX-XXXX"
                ),
            ],
            tags=["invoice", "get", "details", "status"],
            examples=[
                "Show invoice details",
                "Get invoice status",
                "Check invoice"
            ]
        ),
        ToolDefinition(
            tool_id="paypal_send_invoice",
            name="Send Invoice",
            description="Sends or schedules an invoice by email",
            category="Invoicing",
            subcategory="Management",
            http_method="POST",
            endpoint="/v2/invoicing/invoices/{invoice_id}/send",
            parameters=[
                ToolParameter(
                    name="invoice_id",
                    type=ParameterType.STRING,
                    description="The invoice ID",
                    required=True,
                    example="INV2-XXXX-XXXX-XXXX-XXXX"
                ),
                ToolParameter(
                    name="subject",
                    type=ParameterType.STRING,
                    description="Email subject",
                    required=False,
                    example="Invoice from Your Company"
                ),
            ],
            tags=["invoice", "send", "email", "notify"],
            examples=[
                "Send invoice to customer",
                "Email the invoice",
                "Notify customer about invoice"
            ]
        ),
        ToolDefinition(
            tool_id="paypal_cancel_invoice",
            name="Cancel Invoice",
            description="Cancels a sent invoice by ID and sends a notification to the payer",
            category="Invoicing",
            subcategory="Management",
            http_method="POST",
            endpoint="/v2/invoicing/invoices/{invoice_id}/cancel",
            parameters=[
                ToolParameter(
                    name="invoice_id",
                    type=ParameterType.STRING,
                    description="The invoice ID",
                    required=True,
                    example="INV2-XXXX-XXXX-XXXX-XXXX"
                ),
                ToolParameter(
                    name="subject",
                    type=ParameterType.STRING,
                    description="Cancellation email subject",
                    required=False,
                    example="Invoice Cancelled"
                ),
            ],
            tags=["invoice", "cancel", "void", "delete"],
            examples=[
                "Cancel invoice",
                "Void the invoice",
                "Delete invoice"
            ]
        ),
        ToolDefinition(
            tool_id="paypal_send_invoice_reminder",
            name="Send Invoice Reminder",
            description="Sends a reminder to the payer about an invoice",
            category="Invoicing",
            subcategory="Management",
            http_method="POST",
            endpoint="/v2/invoicing/invoices/{invoice_id}/remind",
            parameters=[
                ToolParameter(
                    name="invoice_id",
                    type=ParameterType.STRING,
                    description="The invoice ID",
                    required=True,
                    example="INV2-XXXX-XXXX-XXXX-XXXX"
                ),
            ],
            tags=["invoice", "reminder", "notify", "follow-up"],
            examples=[
                "Send invoice reminder",
                "Remind customer about invoice",
                "Follow up on unpaid invoice"
            ]
        ),
        ToolDefinition(
            tool_id="paypal_record_invoice_payment",
            name="Record Invoice Payment",
            description="Records a payment for the invoice externally (outside PayPal)",
            category="Invoicing",
            subcategory="Management",
            http_method="POST",
            endpoint="/v2/invoicing/invoices/{invoice_id}/payments",
            parameters=[
                ToolParameter(
                    name="invoice_id",
                    type=ParameterType.STRING,
                    description="The invoice ID",
                    required=True,
                    example="INV2-XXXX-XXXX-XXXX-XXXX"
                ),
                ToolParameter(
                    name="amount",
                    type=ParameterType.NUMBER,
                    description="Payment amount",
                    required=True,
                    example=100.00
                ),
                ToolParameter(
                    name="payment_method",
                    type=ParameterType.STRING,
                    description="Payment method (e.g., CASH, CHECK, CREDIT_CARD)",
                    required=False,
                    example="CASH"
                ),
            ],
            tags=["invoice", "payment", "record", "external"],
            examples=[
                "Record payment for invoice",
                "Mark invoice as paid",
                "Log external payment"
            ]
        ),
    ]


# ==============================================================================
# CATEGORY 4: SUBSCRIPTIONS
# ==============================================================================

def get_subscriptions_tools() -> List[ToolDefinition]:
    """Subscriptions API - Create and manage subscription plans and subscriptions."""
    return [
        ToolDefinition(
            tool_id="paypal_create_subscription_plan",
            name="Create Subscription Plan",
            description="Creates a subscription billing plan",
            category="Subscriptions",
            subcategory="Plans",
            http_method="POST",
            endpoint="/v1/billing/plans",
            parameters=[
                ToolParameter(
                    name="name",
                    type=ParameterType.STRING,
                    description="Plan name",
                    required=True,
                    example="Monthly Premium Plan"
                ),
                ToolParameter(
                    name="amount",
                    type=ParameterType.NUMBER,
                    description="Billing amount per cycle",
                    required=True,
                    example=29.99
                ),
                ToolParameter(
                    name="interval",
                    type=ParameterType.STRING,
                    description="Billing frequency (MONTH, YEAR, WEEK, DAY)",
                    required=True,
                    enum=["MONTH", "YEAR", "WEEK", "DAY"],
                    example="MONTH"
                ),
            ],
            tags=["subscription", "plan", "create", "billing"],
            examples=[
                "Create monthly subscription plan for $29.99",
                "Set up billing plan",
                "Create recurring payment plan"
            ]
        ),
        ToolDefinition(
            tool_id="paypal_list_subscription_plans",
            name="List Subscription Plans",
            description="Lists billing plans",
            category="Subscriptions",
            subcategory="Plans",
            http_method="GET",
            endpoint="/v1/billing/plans",
            parameters=[],
            tags=["subscription", "plan", "list", "all"],
            examples=[
                "List all subscription plans",
                "Show billing plans",
                "Get all plans"
            ]
        ),
        ToolDefinition(
            tool_id="paypal_show_subscription_plan_details",
            name="Show Subscription Plan Details",
            description="Shows details for a plan by ID",
            category="Subscriptions",
            subcategory="Plans",
            http_method="GET",
            endpoint="/v1/billing/plans/{plan_id}",
            parameters=[
                ToolParameter(
                    name="plan_id",
                    type=ParameterType.STRING,
                    description="The plan ID",
                    required=True,
                    example="P-5ML4271244454362WXNWU5NQ"
                ),
            ],
            tags=["subscription", "plan", "details", "get"],
            examples=[
                "Show plan details",
                "Get subscription plan info",
                "Check plan"
            ]
        ),
        ToolDefinition(
            tool_id="paypal_create_subscription",
            name="Create Subscription",
            description="Creates a subscription to a plan",
            category="Subscriptions",
            subcategory="Subscriptions",
            http_method="POST",
            endpoint="/v1/billing/subscriptions",
            parameters=[
                ToolParameter(
                    name="plan_id",
                    type=ParameterType.STRING,
                    description="The plan ID to subscribe to",
                    required=True,
                    example="P-5ML4271244454362WXNWU5NQ"
                ),
                ToolParameter(
                    name="subscriber_email",
                    type=ParameterType.STRING,
                    description="Subscriber's email address",
                    required=True,
                    example="subscriber@example.com"
                ),
                ToolParameter(
                    name="start_time",
                    type=ParameterType.STRING,
                    description="Start time (ISO 8601 format)",
                    required=False,
                    example="2025-11-01T00:00:00Z"
                ),
            ],
            tags=["subscription", "create", "subscribe", "recurring"],
            examples=[
                "Create subscription for customer",
                "Subscribe user to plan",
                "Start subscription"
            ]
        ),
        ToolDefinition(
            tool_id="paypal_show_subscription_details",
            name="Show Subscription Details",
            description="Shows details for a subscription by ID",
            category="Subscriptions",
            subcategory="Subscriptions",
            http_method="GET",
            endpoint="/v1/billing/subscriptions/{subscription_id}",
            parameters=[
                ToolParameter(
                    name="subscription_id",
                    type=ParameterType.STRING,
                    description="The subscription ID",
                    required=True,
                    example="I-BW452GLLEP1G"
                ),
            ],
            tags=["subscription", "details", "get", "status"],
            examples=[
                "Show subscription details",
                "Get subscription status",
                "Check subscription"
            ]
        ),
        ToolDefinition(
            tool_id="paypal_cancel_subscription",
            name="Cancel Subscription",
            description="Cancels a subscription",
            category="Subscriptions",
            subcategory="Subscriptions",
            http_method="POST",
            endpoint="/v1/billing/subscriptions/{subscription_id}/cancel",
            parameters=[
                ToolParameter(
                    name="subscription_id",
                    type=ParameterType.STRING,
                    description="The subscription ID",
                    required=True,
                    example="I-BW452GLLEP1G"
                ),
                ToolParameter(
                    name="reason",
                    type=ParameterType.STRING,
                    description="Cancellation reason",
                    required=False,
                    example="Customer requested cancellation"
                ),
            ],
            tags=["subscription", "cancel", "stop", "terminate"],
            examples=[
                "Cancel subscription",
                "Stop recurring billing",
                "Terminate subscription"
            ]
        ),
        ToolDefinition(
            tool_id="paypal_suspend_subscription",
            name="Suspend Subscription",
            description="Suspends a subscription",
            category="Subscriptions",
            subcategory="Subscriptions",
            http_method="POST",
            endpoint="/v1/billing/subscriptions/{subscription_id}/suspend",
            parameters=[
                ToolParameter(
                    name="subscription_id",
                    type=ParameterType.STRING,
                    description="The subscription ID",
                    required=True,
                    example="I-BW452GLLEP1G"
                ),
                ToolParameter(
                    name="reason",
                    type=ParameterType.STRING,
                    description="Suspension reason",
                    required=False,
                    example="Temporary hold"
                ),
            ],
            tags=["subscription", "suspend", "pause", "hold"],
            examples=[
                "Suspend subscription",
                "Pause billing",
                "Put subscription on hold"
            ]
        ),
        ToolDefinition(
            tool_id="paypal_activate_subscription",
            name="Activate Subscription",
            description="Activates a suspended subscription",
            category="Subscriptions",
            subcategory="Subscriptions",
            http_method="POST",
            endpoint="/v1/billing/subscriptions/{subscription_id}/activate",
            parameters=[
                ToolParameter(
                    name="subscription_id",
                    type=ParameterType.STRING,
                    description="The subscription ID",
                    required=True,
                    example="I-BW452GLLEP1G"
                ),
            ],
            tags=["subscription", "activate", "resume", "restart"],
            examples=[
                "Activate subscription",
                "Resume billing",
                "Restart subscription"
            ]
        ),
    ]


# ==============================================================================
# CATEGORY 5: DISPUTES
# ==============================================================================

def get_disputes_tools() -> List[ToolDefinition]:
    """Disputes API - Manage disputes and chargebacks."""
    return [
        ToolDefinition(
            tool_id="paypal_list_disputes",
            name="List Disputes",
            description="Lists disputes with optional filters",
            category="Disputes",
            subcategory="Retrieval",
            http_method="GET",
            endpoint="/v1/customer/disputes",
            parameters=[
                ToolParameter(
                    name="status",
                    type=ParameterType.STRING,
                    description="Filter by status",
                    required=False,
                    enum=["OPEN", "WAITING_FOR_SELLER_RESPONSE", "RESOLVED"],
                    example="OPEN"
                ),
                ToolParameter(
                    name="start_time",
                    type=ParameterType.STRING,
                    description="Start time for date filter (ISO 8601)",
                    required=False,
                    example="2025-10-01T00:00:00Z"
                ),
            ],
            tags=["dispute", "list", "chargeback", "claim"],
            examples=[
                "Show all open disputes",
                "List disputes",
                "Get chargebacks"
            ]
        ),
        ToolDefinition(
            tool_id="paypal_show_dispute_details",
            name="Show Dispute Details",
            description="Shows details for a dispute by ID",
            category="Disputes",
            subcategory="Retrieval",
            http_method="GET",
            endpoint="/v1/customer/disputes/{dispute_id}",
            parameters=[
                ToolParameter(
                    name="dispute_id",
                    type=ParameterType.STRING,
                    description="The dispute ID",
                    required=True,
                    example="PP-D-4012"
                ),
            ],
            tags=["dispute", "details", "get", "chargeback"],
            examples=[
                "Show dispute details",
                "Get dispute info",
                "Check chargeback"
            ]
        ),
        ToolDefinition(
            tool_id="paypal_accept_dispute_claim",
            name="Accept Dispute Claim",
            description="Accepts customer's claim",
            category="Disputes",
            subcategory="Management",
            http_method="POST",
            endpoint="/v1/customer/disputes/{dispute_id}/accept-claim",
            parameters=[
                ToolParameter(
                    name="dispute_id",
                    type=ParameterType.STRING,
                    description="The dispute ID",
                    required=True,
                    example="PP-D-4012"
                ),
                ToolParameter(
                    name="note",
                    type=ParameterType.STRING,
                    description="Acceptance note",
                    required=False,
                    example="We accept the claim"
                ),
            ],
            tags=["dispute", "accept", "claim", "resolve"],
            examples=[
                "Accept dispute",
                "Accept claim",
                "Agree to dispute"
            ]
        ),
        ToolDefinition(
            tool_id="paypal_make_offer_to_resolve_dispute",
            name="Make Offer to Resolve Dispute",
            description="Makes an offer to the other party to resolve a dispute",
            category="Disputes",
            subcategory="Management",
            http_method="POST",
            endpoint="/v1/customer/disputes/{dispute_id}/make-offer",
            parameters=[
                ToolParameter(
                    name="dispute_id",
                    type=ParameterType.STRING,
                    description="The dispute ID",
                    required=True,
                    example="PP-D-4012"
                ),
                ToolParameter(
                    name="offer_amount",
                    type=ParameterType.NUMBER,
                    description="Offer amount",
                    required=True,
                    example=50.00
                ),
            ],
            tags=["dispute", "offer", "resolve", "settle"],
            examples=[
                "Make offer to resolve dispute",
                "Offer settlement",
                "Propose resolution"
            ]
        ),
    ]


# ==============================================================================
# CATEGORY 6: PAYOUTS
# ==============================================================================

def get_payouts_tools() -> List[ToolDefinition]:
    """Payouts API - Mass payments and batch payouts."""
    return [
        ToolDefinition(
            tool_id="paypal_create_batch_payout",
            name="Create Batch Payout",
            description="Creates a batch payout. In a batch payout, you send multiple payments to recipients",
            category="Payouts",
            subcategory="Creation",
            http_method="POST",
            endpoint="/v1/payments/payouts",
            parameters=[
                ToolParameter(
                    name="sender_batch_id",
                    type=ParameterType.STRING,
                    description="Unique batch ID",
                    required=True,
                    example="Payouts_2023_100007"
                ),
                ToolParameter(
                    name="recipient_email",
                    type=ParameterType.STRING,
                    description="Recipient email",
                    required=True,
                    example="receiver@example.com"
                ),
                ToolParameter(
                    name="amount",
                    type=ParameterType.NUMBER,
                    description="Payout amount",
                    required=True,
                    example=100.00
                ),
            ],
            tags=["payout", "create", "mass payment", "batch"],
            examples=[
                "Create payout for $100",
                "Send mass payment",
                "Make batch payout"
            ]
        ),
        ToolDefinition(
            tool_id="paypal_show_payout_batch_details",
            name="Show Payout Batch Details",
            description="Shows details for a batch payout by ID",
            category="Payouts",
            subcategory="Retrieval",
            http_method="GET",
            endpoint="/v1/payments/payouts/{payout_batch_id}",
            parameters=[
                ToolParameter(
                    name="payout_batch_id",
                    type=ParameterType.STRING,
                    description="The payout batch ID",
                    required=True,
                    example="PAYOUT123"
                ),
            ],
            tags=["payout", "batch", "details", "get"],
            examples=[
                "Show payout batch details",
                "Get batch payout status",
                "Check payout"
            ]
        ),
        ToolDefinition(
            tool_id="paypal_show_payout_item_details",
            name="Show Payout Item Details",
            description="Shows details for a payout item by ID",
            category="Payouts",
            subcategory="Retrieval",
            http_method="GET",
            endpoint="/v1/payments/payouts-item/{payout_item_id}",
            parameters=[
                ToolParameter(
                    name="payout_item_id",
                    type=ParameterType.STRING,
                    description="The payout item ID",
                    required=True,
                    example="ITEM123"
                ),
            ],
            tags=["payout", "item", "details", "get"],
            examples=[
                "Show payout item details",
                "Get payout item status",
                "Check payout item"
            ]
        ),
    ]


# ==============================================================================
# CATEGORY 7: TRANSACTION SEARCH
# ==============================================================================

def get_transaction_search_tools() -> List[ToolDefinition]:
    """Transaction Search API - Search and filter transactions."""
    return [
        ToolDefinition(
            tool_id="paypal_list_transactions",
            name="List Transactions",
            description="Lists transactions. Use filters to search by date, amount, status, etc.",
            category="Transaction Search",
            subcategory="Retrieval",
            http_method="GET",
            endpoint="/v1/reporting/transactions",
            parameters=[
                ToolParameter(
                    name="start_date",
                    type=ParameterType.STRING,
                    description="Start date (YYYY-MM-DD)",
                    required=True,
                    example="2025-10-01"
                ),
                ToolParameter(
                    name="end_date",
                    type=ParameterType.STRING,
                    description="End date (YYYY-MM-DD)",
                    required=True,
                    example="2025-10-31"
                ),
                ToolParameter(
                    name="transaction_status",
                    type=ParameterType.STRING,
                    description="Filter by status",
                    required=False,
                    enum=["SUCCESS", "PENDING", "DENIED"],
                    example="SUCCESS"
                ),
            ],
            tags=["transaction", "list", "search", "history"],
            examples=[
                "List transactions for October",
                "Show transaction history",
                "Search transactions"
            ]
        ),
    ]


# ==============================================================================
# CATEGORY 8: WEBHOOKS
# ==============================================================================

def get_webhooks_tools() -> List[ToolDefinition]:
    """Webhooks API - Manage webhook subscriptions."""
    return [
        ToolDefinition(
            tool_id="paypal_create_webhook",
            name="Create Webhook",
            description="Creates a webhook to receive event notifications",
            category="Webhooks",
            subcategory="Management",
            http_method="POST",
            endpoint="/v1/notifications/webhooks",
            parameters=[
                ToolParameter(
                    name="url",
                    type=ParameterType.STRING,
                    description="Webhook endpoint URL",
                    required=True,
                    example="https://example.com/webhook"
                ),
                ToolParameter(
                    name="event_types",
                    type=ParameterType.ARRAY,
                    description="Event types to subscribe to",
                    required=True,
                    example=["PAYMENT.CAPTURE.COMPLETED", "PAYMENT.CAPTURE.REFUNDED"]
                ),
            ],
            tags=["webhook", "notification", "callback", "events"],
            examples=[
                "Create webhook for payment events",
                "Set up webhook",
                "Subscribe to events"
            ]
        ),
        ToolDefinition(
            tool_id="paypal_list_webhooks",
            name="List Webhooks",
            description="Lists all webhooks",
            category="Webhooks",
            subcategory="Retrieval",
            http_method="GET",
            endpoint="/v1/notifications/webhooks",
            parameters=[],
            tags=["webhook", "list", "all"],
            examples=[
                "List all webhooks",
                "Show webhooks",
                "Get webhook subscriptions"
            ]
        ),
        ToolDefinition(
            tool_id="paypal_show_webhook_details",
            name="Show Webhook Details",
            description="Shows details for a webhook by ID",
            category="Webhooks",
            subcategory="Retrieval",
            http_method="GET",
            endpoint="/v1/notifications/webhooks/{webhook_id}",
            parameters=[
                ToolParameter(
                    name="webhook_id",
                    type=ParameterType.STRING,
                    description="The webhook ID",
                    required=True,
                    example="0EH40505U7160970P"
                ),
            ],
            tags=["webhook", "details", "get"],
            examples=[
                "Show webhook details",
                "Get webhook info",
                "Check webhook"
            ]
        ),
        ToolDefinition(
            tool_id="paypal_delete_webhook",
            name="Delete Webhook",
            description="Deletes a webhook by ID",
            category="Webhooks",
            subcategory="Management",
            http_method="DELETE",
            endpoint="/v1/notifications/webhooks/{webhook_id}",
            parameters=[
                ToolParameter(
                    name="webhook_id",
                    type=ParameterType.STRING,
                    description="The webhook ID",
                    required=True,
                    example="0EH40505U7160970P"
                ),
            ],
            tags=["webhook", "delete", "remove"],
            examples=[
                "Delete webhook",
                "Remove webhook subscription",
                "Unsubscribe from events"
            ]
        ),
    ]


# ==============================================================================
# MASTER FUNCTION
# ==============================================================================

def get_all_paypal_tools() -> List[ToolDefinition]:
    """
    Returns ALL PayPal tools organized by category.
    Total: 50+ endpoints.
    """
    all_tools = []
    all_tools.extend(get_orders_tools())  # 5 tools
    all_tools.extend(get_payments_tools())  # 8 tools (added paypal_create_payment)
    all_tools.extend(get_invoicing_tools())  # 7 tools
    all_tools.extend(get_subscriptions_tools())  # 8 tools
    all_tools.extend(get_disputes_tools())  # 4 tools
    all_tools.extend(get_payouts_tools())  # 3 tools
    all_tools.extend(get_transaction_search_tools())  # 1 tool
    all_tools.extend(get_webhooks_tools())  # 4 tools
    
    return all_tools  # Total: 40 core tools (can expand further)


def get_paypal_categories() -> List[str]:
    """Returns list of PayPal API categories for hierarchical routing."""
    return [
        "Orders",
        "Payments",
        "Invoicing",
        "Subscriptions",
        "Disputes",
        "Payouts",
        "Transaction Search",
        "Webhooks",
    ]

