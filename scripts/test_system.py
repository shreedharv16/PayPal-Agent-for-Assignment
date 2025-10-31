"""
Test the complete system end-to-end.
Runs example queries through the workflow.
"""
import sys
import os

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.tools.registry import ToolRegistry
from src.graph.workflow import AgentWorkflow
from src.utils.logger import get_logger

logger = get_logger(__name__)


def test_system():
    """Test the system with example queries."""
    try:
        print("=" * 60)
        print("PAYPAL AGENT SYSTEM TEST")
        print("=" * 60)
        
        # Initialize components
        print("\n1. Initializing system...")
        registry = ToolRegistry()
        workflow = AgentWorkflow(registry)
        print("   ✓ System initialized")
        
        # Test queries
        test_queries = [
            {
                "query": "Create an invoice for $100 to john@example.com",
                "expected_category": "Invoicing"
            },
            {
                "query": "Refund $50 to customer",
                "expected_category": "Payments"
            },
            {
                "query": "What disputes are open?",
                "expected_category": "Disputes"
            },
            {
                "query": "How do I handle chargebacks?",
                "expected_category": "Documentation (RAG)"
            }
        ]
        
        print("\n2. Running test queries...\n")
        
        for i, test in enumerate(test_queries, 1):
            print(f"\n{'='*60}")
            print(f"Test {i}: {test['query']}")
            print(f"{'='*60}")
            
            try:
                result = workflow.run(
                    user_query=test["query"],
                    user_id="test_user",
                    session_id=f"test_session_{i}"
                )
                
                print(f"\nSuccess: {result['success']}")
                print(f"Category: {result['metadata'].get('category', 'N/A')}")
                print(f"Tools Used: {', '.join(result['metadata'].get('tools_used', []))}")
                print(f"\nResponse:\n{result['response']}")
                
                if result['success']:
                    print("\n✓ Test passed")
                else:
                    print("\n✗ Test failed")
            
            except Exception as e:
                print(f"\n✗ Test failed with error: {e}")
        
        print("\n" + "="*60)
        print("TEST SUITE COMPLETED")
        print("="*60)
        
    except Exception as e:
        logger.error("system_test_failed", error=str(e))
        print(f"\n✗ System test failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    test_system()

