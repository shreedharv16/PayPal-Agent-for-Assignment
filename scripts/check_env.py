"""
Check and validate environment configuration.
Helps diagnose Azure VNet issues and test connectivity.
"""
import sys
import os

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.config import settings


def check_configuration():
    """Check current configuration and provide recommendations."""
    print("=" * 60)
    print("PAYPAL AGENT - ENVIRONMENT CONFIGURATION CHECK")
    print("=" * 60)
    
    print("\n[CONFIG] Current Configuration:")
    print(f"  LLM Provider: {settings.llm_provider}")
    print(f"  Environment: {settings.environment}")
    
    # Check Gemini
    if settings.llm_provider == "gemini":
        print("\n[GEMINI] Google Gemini Configuration:")
        print(f"  Model: {settings.gemini_model}")
        print(f"  Embedding Model: {settings.gemini_embedding_model}")
        print(f"  Vector Dimension: {settings.vector_dimension}")
        print(f"  API Key: {'[OK] Set' if settings.gemini_api_key else '[!] Missing'}")
        
        if not settings.gemini_api_key:
            print("\n[!] Gemini API Key is missing!")
    
    # Check Azure OpenAI
    elif settings.llm_provider == "azure":
        print("\n[AZURE] Azure OpenAI Configuration:")
        print(f"  Endpoint: {settings.azure_openai_endpoint}")
        print(f"  Deployment: {settings.azure_openai_deployment}")
        print(f"  Embedding Deployment: {settings.azure_openai_embedding_deployment}")
        print(f"  API Version: {settings.azure_openai_api_version}")
        print(f"  API Key: {'[OK] Set' if settings.azure_openai_api_key else '[!] Missing'}")
        
        if not settings.azure_openai_api_key:
            print("\n[!] Azure OpenAI API Key is missing!")
    
    # Check OpenAI
    elif settings.llm_provider == "openai":
        print("\n[OPENAI] OpenAI Configuration:")
        print(f"  API Key: {'[OK] Set' if settings.openai_api_key else '[!] Not set'}")
    
    # Check Qdrant
    print("\n[QDRANT] Qdrant Configuration:")
    print(f"  URL: {settings.qdrant_url}")
    print(f"  API Key: {'[OK] Set' if settings.qdrant_api_key else '[!] Not set (optional for local)'}")
    
    # Check PayPal
    print("\n[PAYPAL] PayPal Configuration:")
    print(f"  Mode: {settings.paypal_mode}")
    print(f"  Client ID: {'[OK] Set' if settings.paypal_client_id else '[!] Empty (using defaults)'}")
    print(f"  Client Secret: {'[OK] Set' if settings.paypal_client_secret else '[!] Empty (using defaults)'}")
    
    # Provide recommendations
    print("\n" + "=" * 60)
    print("RECOMMENDATIONS:")
    print("=" * 60)
    
    if settings.llm_provider == "gemini":
        if not settings.gemini_api_key:
            print("\n[!] Gemini API Key is missing!")
            print("   1. Get your free API key from: https://makersuite.google.com/app/apikey")
            print("   2. Add GEMINI_API_KEY to your .env file")
            print("   3. Run: python create_env.py (and update the API key)")
        else:
            print("\n[OK] Gemini is properly configured!")
            print("   You're ready to use the PayPal agent with Google Gemini.")
    
    elif settings.llm_provider == "azure":
        print("\n[!] Using Azure OpenAI (Consider switching to Gemini)")
        print("   To switch to Gemini:")
        print("   1. Set LLM_PROVIDER=gemini in your .env file")
        print("   2. Add your GEMINI_API_KEY to .env")
        print("   3. Update VECTOR_DIMENSION=768")
        
        if not settings.azure_openai_api_key:
            print("\n   [ERROR] Azure OpenAI API Key is missing!")
    
    elif settings.llm_provider == "openai":
        print("\n[!] Using OpenAI (Consider switching to Gemini for free API access)")
        print("   To switch to Gemini:")
        print("   1. Set LLM_PROVIDER=gemini in your .env file")
        print("   2. Add your GEMINI_API_KEY to .env")
        print("   3. Update VECTOR_DIMENSION=768")
        
        if not settings.openai_api_key:
            print("\n   [ERROR] OpenAI API key is missing!")
            print("      Add OPENAI_API_KEY to your .env file")
    
    print("\n" + "=" * 60)


if __name__ == "__main__":
    # Set UTF-8 encoding for Windows console
    if sys.platform == 'win32':
        try:
            import io
            sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
        except:
            pass  # If it fails, continue without UTF-8
    
    try:
        check_configuration()
    except Exception as e:
        print(f"\n[ERROR] Error checking configuration: {e}")
        sys.exit(1)

