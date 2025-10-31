"""
Import PayPal Tools into Tool Registry
Registers all PayPal API tools with embeddings in Qdrant.
"""
import sys
import os

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.tools.registry import ToolRegistry
from src.tools.paypal_tools_expanded import get_all_paypal_tools, get_paypal_categories
from src.utils.logger import get_logger

logger = get_logger(__name__)


def import_tools():
    """Import all expanded PayPal tools into the registry."""
    try:
        logger.info("importing_expanded_paypal_tools")
        print("=" * 60)
        print("IMPORTING EXPANDED PAYPAL TOOLS")
        print("=" * 60)
        
        # Initialize registry
        registry = ToolRegistry()
        
        # Get all PayPal tools (expanded to 50+)
        tools = get_all_paypal_tools()
        categories = get_paypal_categories()
        
        logger.info("tools_loaded", count=len(tools), categories=len(categories))
        print(f"\nFound {len(tools)} PayPal API tools across {len(categories)} categories")
        print(f"Categories: {', '.join(categories)}")
        
        # Show breakdown by category
        print("\nTools by category:")
        from collections import Counter
        tool_counts = Counter([t.category for t in tools])
        for category, count in sorted(tool_counts.items()):
            print(f"  - {category}: {count} tools")
        
        # Register each tool
        for tool in tools:
            print(f"  - Registering {tool.name}...")
            registry.register_tool(tool)
        
        # Verify
        total_count = registry.get_tool_count()
        logger.info("tools_imported", total_count=total_count)
        
        print(f"\n[OK] Successfully imported {len(tools)} tools!")
        print(f"[OK] Total tools in registry: {total_count}")
        
        # Test hierarchical search (category filtering)
        print("\n" + "=" * 60)
        print("TESTING HIERARCHICAL SEARCH")
        print("=" * 60)
        
        test_cases = [
            ("create an invoice", "Invoicing"),
            ("refund a payment", "Payments"),
            ("cancel subscription", "Subscriptions"),
            ("list disputes", "Disputes"),
        ]
        
        for query, category in test_cases:
            print(f"\nQuery: '{query}' | Category: {category}")
            results = registry.search_tools(query, limit=3, category=category)
            print(f"  Found {len(results)} tools:")
            for result in results:
                print(f"    - {result['name']} (score: {result['score']:.2f})")
        
        logger.info("tool_import_completed")
        print("\n" + "=" * 60)
        print("[OK] EXPANDED TOOL IMPORT COMPLETED!")
        print("=" * 60)
        print(f"Total: {len(tools)} tools across {len(categories)} categories")
        print("Ready for hierarchical routing with scalability to 100+ tools!")
        
    except Exception as e:
        logger.error("tool_import_failed", error=str(e))
        print(f"\n[ERROR] Failed to import tools: {e}")
        sys.exit(1)


if __name__ == "__main__":
    # Set UTF-8 encoding for Windows console
    if sys.platform == 'win32':
        try:
            import io
            sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
        except:
            pass  # If it fails, continue without UTF-8
    
    import_tools()

