"""
PayPal API Client - REAL API Integration
Makes actual API calls to PayPal using their public sandbox.
Based on: https://www.postman.com/paypal/paypal-public-api-workspace/collection/ujhlb45/paypal-apis
"""
import requests
import base64
from typing import Dict, Any, Optional
from datetime import datetime, timedelta
from src.config import settings
from src.utils.logger import get_logger

logger = get_logger(__name__)


class PayPalClient:
    """
    Client for making REAL PayPal API calls.
    Uses PayPal's public sandbox environment from Postman collection.
    """
    
    # PayPal URLs
    SANDBOX_BASE_URL = "https://api-m.sandbox.paypal.com"
    LIVE_BASE_URL = "https://api-m.paypal.com"
    
    # Public sandbox credentials from PayPal Postman collection
    # These are the default test credentials provided by PayPal
    DEFAULT_CLIENT_ID = "AeA1QIZXiflr1_-r0U2UbWTziOWX1GRQer5jkUq4ZfWT5qwb6qQRPq7jDtv57TL4POEEezGLdutcxnkJ"
    DEFAULT_SECRET = "ECYYrrSHdKfk_Q0EdvzdGkzj58a66kKaUQ68vI6xgRvHwLqiN9dbdScbSV1Dz_dA8-sGeWzJbg7vYYYg"
    
    def __init__(self):
        """Initialize PayPal client with public credentials."""
        self.base_url = self.SANDBOX_BASE_URL if settings.paypal_mode == "sandbox" else self.LIVE_BASE_URL
        
        # Use environment credentials or default public sandbox credentials
        # Check for empty string as well as None
        self.client_id = settings.paypal_client_id if settings.paypal_client_id else self.DEFAULT_CLIENT_ID
        self.client_secret = settings.paypal_client_secret if settings.paypal_client_secret else self.DEFAULT_SECRET
        
        # Log which credentials are being used
        if settings.paypal_client_id and settings.paypal_client_secret:
            logger.info("paypal_using_custom_credentials", client_id_prefix=self.client_id[:15])
        else:
            logger.info("paypal_using_default_credentials")
        
        self.access_token = None
        self.token_expires_at = None
        
        logger.info(
            "paypal_client_initialized",
            mode=settings.paypal_mode,
            using_default_creds=not settings.paypal_client_id
        )
    
    def _get_access_token(self) -> str:
        """Get OAuth2 access token from PayPal."""
        # Return cached token if still valid
        if self.access_token and self.token_expires_at:
            if datetime.now() < self.token_expires_at:
                return self.access_token
        
        try:
            # Create Basic Auth
            auth_string = f"{self.client_id}:{self.client_secret}"
            auth_b64 = base64.b64encode(auth_string.encode()).decode()
            
            url = f"{self.base_url}/v1/oauth2/token"
            headers = {
                "Authorization": f"Basic {auth_b64}",
                "Content-Type": "application/x-www-form-urlencoded"
            }
            data = {"grant_type": "client_credentials"}
            
            response = requests.post(url, headers=headers, data=data, timeout=10)
            response.raise_for_status()
            
            token_data = response.json()
            self.access_token = token_data["access_token"]
            expires_in = token_data.get("expires_in", 3600)
            self.token_expires_at = datetime.now() + timedelta(seconds=expires_in - 60)
            
            logger.info("paypal_token_obtained", expires_in=expires_in)
            return self.access_token
        
        except Exception as e:
            logger.error("paypal_auth_failed", error=str(e))
            raise Exception(f"PayPal authentication failed: {str(e)}")
    
    def _request(self, method: str, endpoint: str, data: Optional[Dict] = None, params: Optional[Dict] = None, extra_headers: Optional[Dict] = None) -> Dict[str, Any]:
        """Make authenticated request to PayPal API."""
        try:
            token = self._get_access_token()
            url = f"{self.base_url}{endpoint}"
            headers = {
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
                "Accept": "application/json"
            }
            
            # Add any extra headers (like Prefer: return=representation)
            if extra_headers:
                headers.update(extra_headers)
            
            logger.info("paypal_api_call", method=method, endpoint=endpoint)
            
            response = requests.request(
                method=method,
                url=url,
                headers=headers,
                json=data,
                params=params,
                timeout=settings.request_timeout
            )
            
            logger.info("paypal_response", 
                       status=response.status_code, 
                       endpoint=endpoint,
                       content_length=len(response.text) if response.text else 0,
                       content_type=response.headers.get('Content-Type', 'unknown'))
            
            # Log raw response for debugging
            if response.text:
                print(f"\n{'='*80}")
                print(f"PAYPAL RAW RESPONSE - {endpoint}")
                print(f"Status: {response.status_code}")
                print(f"Content-Type: {response.headers.get('Content-Type', 'unknown')}")
                print(f"Raw Response (first 1000 chars):")
                print(response.text[:1000])
                print(f"{'='*80}\n")
                
                logger.info("paypal_raw_response", 
                           endpoint=endpoint,
                           status=response.status_code,
                           raw_text=response.text[:1000])  # First 1000 chars
            
            if response.status_code >= 400:
                error = response.json() if response.text else {}
                logger.error("paypal_error", status=response.status_code, error=error)
                raise Exception(f"PayPal API Error {response.status_code}: {error}")
            
            # Parse response
            if response.text:
                try:
                    result = response.json()
                    
                    # Debug: Log first 500 chars of response to see structure
                    logger.info("paypal_response_parsed", 
                               status=response.status_code,
                               has_id="id" in result if isinstance(result, dict) else False,
                               result_type=type(result).__name__,
                               result_keys=list(result.keys()) if isinstance(result, dict) else "not_dict",
                               response_preview=str(result)[:500])
                    
                    # If result is a list and looks like links array, it's wrong - we need the full response
                    if isinstance(result, list):
                        logger.error("paypal_returned_list_not_object", 
                                    list_length=len(result),
                                    first_item_keys=list(result[0].keys()) if result and isinstance(result[0], dict) else None)
                    
                    return result
                except Exception as e:
                    logger.error("paypal_response_parse_error", error=str(e), raw_text=response.text[:200])
                    raise
            else:
                return {"status": "success"}
        
        except requests.exceptions.RequestException as e:
            logger.error("paypal_request_failed", error=str(e))
            raise
    
    # ==================== INVOICING ====================
    
    def create_invoice(self, recipient_email: str, amount: float, currency: str = "USD", note: str = "") -> Dict:
        """POST /v2/invoicing/invoices"""
        data = {
            "detail": {
                "invoice_number": f"INV-{datetime.now().strftime('%Y%m%d%H%M%S')}",
                "invoice_date": datetime.now().strftime("%Y-%m-%d"),
                "currency_code": currency,
                "note": note
            },
            "invoicer": {"email_address": settings.paypal_merchant_email if hasattr(settings, 'paypal_merchant_email') and settings.paypal_merchant_email else "sb-43merchant@business.example.com"},
            "primary_recipients": [{"billing_info": {"email_address": recipient_email}}],
            "items": [{
                "name": "Service",
                "quantity": "1",
                "unit_amount": {"currency_code": currency, "value": str(amount)}
            }]
        }
        
        # Use Prefer header to get full response instead of just links
        extra_headers = {"Prefer": "return=representation"}
        response = self._request("POST", "/v2/invoicing/invoices", data=data, extra_headers=extra_headers)
        
        # Handle different response formats
        invoice_id = None
        if response and isinstance(response, dict):
            if "id" in response:
                # Full invoice object returned
                invoice_id = response["id"]
                logger.info("invoice_created_full_response", 
                           invoice_id=invoice_id, 
                           invoice_number=data["detail"]["invoice_number"])
            elif "href" in response:
                # Only link object returned - extract ID from URL
                # Format: https://api.sandbox.paypal.com/v2/invoicing/invoices/INV2-XXXX-XXXX-XXXX-XXXX
                href = response["href"]
                invoice_id = href.split("/")[-1]
                logger.info("invoice_created_from_link", 
                           invoice_id=invoice_id, 
                           href=href)
                # Augment response with extracted ID
                response["id"] = invoice_id
                response["status"] = "DRAFT"
                response["_extracted_from_link"] = True
            else:
                logger.warning("invoice_created_unexpected_format", 
                             response_keys=list(response.keys()))
        
        return response
    
    def send_invoice(self, invoice_id: str, subject: str = "Invoice") -> Dict:
        """POST /v2/invoicing/invoices/{invoice_id}/send"""
        data = {"subject": subject, "send_to_recipient": True}
        return self._request("POST", f"/v2/invoicing/invoices/{invoice_id}/send", data=data)
    
    def get_invoice(self, invoice_id: str) -> Dict:
        """GET /v2/invoicing/invoices/{invoice_id}"""
        return self._request("GET", f"/v2/invoicing/invoices/{invoice_id}")
    
    # ==================== PAYMENTS ====================
    
    def create_payment(self, amount: float, currency: str = "USD", description: str = "") -> Dict:
        """POST /v2/checkout/orders"""
        data = {
            "intent": "CAPTURE",
            "purchase_units": [{
                "amount": {"currency_code": currency, "value": str(amount)},
                "description": description
            }]
        }
        response = self._request("POST", "/v2/checkout/orders", data=data)
        
        # Log the response structure for debugging
        if response and "id" in response:
            logger.info("payment_created", 
                       payment_id=response["id"], 
                       amount=amount,
                       response_keys=list(response.keys()))
        
        return response
    
    def capture_payment(self, authorization_id: str, amount: Optional[float] = None) -> Dict:
        """POST /v2/payments/authorizations/{authorization_id}/capture"""
        data = {}
        if amount:
            data = {"amount": {"currency_code": "USD", "value": str(amount)}}
        return self._request("POST", f"/v2/payments/authorizations/{authorization_id}/capture", data=data)
    
    def refund_payment(self, capture_id: str, amount: Optional[float] = None, note: str = "") -> Dict:
        """POST /v2/payments/captures/{capture_id}/refund"""
        data = {}
        if amount:
            data["amount"] = {"currency_code": "USD", "value": str(amount)}
        if note:
            data["note_to_payer"] = note
        return self._request("POST", f"/v2/payments/captures/{capture_id}/refund", data=data)
    
    def show_payment_details(self, payment_id: str) -> Dict:
        """GET /v2/checkout/orders/{payment_id}"""
        return self._request("GET", f"/v2/checkout/orders/{payment_id}")
    
    # ==================== SUBSCRIPTIONS ====================
    
    def create_subscription(self, plan_id: str, subscriber_email: str, start_time: Optional[str] = None) -> Dict:
        """POST /v1/billing/subscriptions"""
        data = {"plan_id": plan_id, "subscriber": {"email_address": subscriber_email}}
        if start_time:
            data["start_time"] = start_time
        return self._request("POST", "/v1/billing/subscriptions", data=data)
    
    def cancel_subscription(self, subscription_id: str, reason: str = "") -> Dict:
        """POST /v1/billing/subscriptions/{subscription_id}/cancel"""
        data = {"reason": reason} if reason else {}
        return self._request("POST", f"/v1/billing/subscriptions/{subscription_id}/cancel", data=data)
    
    # ==================== DISPUTES ====================
    
    def list_disputes(self, status: Optional[str] = None, start_time: Optional[str] = None) -> Dict:
        """GET /v1/customer/disputes"""
        params = {}
        if status:
            params["dispute_state"] = status
        if start_time:
            params["start_time"] = start_time
        return self._request("GET", "/v1/customer/disputes", params=params)
    
    def show_dispute_details(self, dispute_id: str) -> Dict:
        """GET /v1/customer/disputes/{dispute_id}"""
        return self._request("GET", f"/v1/customer/disputes/{dispute_id}")
    
    # ==================== WEBHOOKS ====================
    
    def create_webhook(self, url: str, event_types: list) -> Dict:
        """POST /v1/notifications/webhooks"""
        data = {"url": url, "event_types": [{"name": event} for event in event_types]}
        return self._request("POST", "/v1/notifications/webhooks", data=data)


# Singleton instance
_client = None

def get_paypal_client(force_recreate: bool = False) -> PayPalClient:
    """
    Get PayPal client singleton.
    
    Args:
        force_recreate: If True, recreate the client even if one exists.
                       Useful after credentials change.
    """
    global _client
    if _client is None or force_recreate:
        _client = PayPalClient()
    return _client

def reset_paypal_client():
    """Reset the PayPal client singleton. Useful for testing or credential changes."""
    global _client
    _client = None
