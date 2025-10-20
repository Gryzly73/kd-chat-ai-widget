"""
YandexGPT API Key Validator
Проверяет валидность API ключа напрямую
"""

import asyncio
import os
import sys
from pathlib import Path

# Add backend to path
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from app.core.config import settings


async def test_api_key_directly():
    """Test API key directly with YandexGPT"""
    print("🔑 Direct API Key Test")
    print("=" * 40)
    
    api_key = settings.yandexai.api_key
    folder_id = settings.yandexai.folder_id
    
    if not api_key or api_key in ['test_key', 'your_yandex_gpt_api_key_here']:
        print("❌ No valid API key found")
        print("💡 Please set real API key in .env file")
        return False
    
    print(f"🔑 Testing API Key: {api_key[:8]}...{api_key[-4:]}")
    print(f"📁 Folder ID: {folder_id}")
    
    try:
        from openai import AsyncOpenAI
        
        # Create client
        client = AsyncOpenAI(
            base_url="https://llm.api.cloud.yandex.net/v1",
            api_key=api_key,
        )
        
        model = f"gpt://{folder_id}/yandexgpt-lite/latest"
        
        print(f"🤖 Model: {model}")
        print("🔄 Testing connection...")
        
        # Test simple request
        response = await client.chat.completions.create(
            model=model,
            messages=[
                {"role": "user", "content": "Привет! Ответь одним словом."}
            ],
            temperature=0.1,
            max_tokens=10
        )
        
        content = response.choices[0].message.content
        print(f"✅ Success! Response: {content}")
        return True
        
    except Exception as e:
        print(f"❌ Error: {e}")
        
        # Analyze error
        error_str = str(e)
        if "401" in error_str or "Unauthenticated" in error_str:
            print("💡 This is an authentication error")
            print("💡 Possible causes:")
            print("   • API key is invalid or expired")
            print("   • API key doesn't have access to YandexGPT")
            print("   • Folder ID is incorrect")
            print("   • API key format is wrong")
        elif "403" in error_str or "Forbidden" in error_str:
            print("💡 This is a permission error")
            print("💡 Possible causes:")
            print("   • API key doesn't have YandexGPT permissions")
            print("   • Folder doesn't have YandexGPT service enabled")
        elif "404" in error_str:
            print("💡 This is a not found error")
            print("💡 Possible causes:")
            print("   • Model name is incorrect")
            print("   • Folder ID is wrong")
        elif "429" in error_str:
            print("💡 This is a rate limit error")
            print("💡 Possible causes:")
            print("   • Too many requests")
            print("   • Quota exceeded")
        
        return False


async def main():
    """Main test function"""
    print("🚀 YandexGPT API Key Validator")
    print("=" * 50)
    
    # Check configuration
    print("🔧 Configuration Check:")
    print(f"   Provider: {settings.ai.provider}")
    print(f"   API Key: {settings.yandexai.api_key[:8]}...{settings.yandexai.api_key[-4:] if len(settings.yandexai.api_key) > 12 else '***'}")
    print(f"   Folder ID: {settings.yandexai.folder_id}")
    print(f"   Model: {settings.yandexai.model}")
    
    print()
    
    # Test API key
    success = await test_api_key_directly()
    
    print()
    print("📋 Summary:")
    print("=" * 50)
    
    if success:
        print("✅ API key is valid and working!")
        print("💡 You can now run real LLM tests")
    else:
        print("❌ API key test failed")
        print("💡 Check your .env file and API key settings")
        print("💡 Run: diagnose_api_keys.bat for detailed analysis")


if __name__ == "__main__":
    asyncio.run(main())
