"""
Simple LLM Test Script
Проверяет подключение к LLM и выводит ответ в консоль
"""

import asyncio
import json
import sys
import os
from typing import Dict, Any, List

# Add the backend directory to Python path
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

# Mock environment variables for testing
"""
#os.environ.update({
#    'postgres_user': 'test_user',
#    'postgres_password': 'test_password', 
#    'postgres_db': 'test_db',
#    'postgres_host': '127.0.0.1',
#    'postgres_port': '5432',
 #   'mysql_user': 'test_user',
#    'mysql_password': 'test_password',
#    'mysql_db': 'test_db',
#    'mysql_host': '127.0.0.1',
#    'mysql_port': '3306',
#    'yandex_gpt_api_key': 'test_key',
#    'yandex_gpt_folder_id': 'test_folder',
#    'ai_provider': 'yandex',
#    'ai_model': 'test_model',
#    'ai_api_key': 'test_key',
#    'ollama_model': 'test_model',
#    'ollama_base_url': 'http://localhost:11434'
#})
"""

from app.services.ai_service import AIService
from app.schemas.prompt import Prompt
from app.services.ai_providers import ProviderResponse


class LLMTester:
    """Simple LLM testing class"""
    
    def __init__(self):
        self.ai_service = AIService()
    
    async def test_basic_connection(self):
        """Test basic LLM connection"""
        print("🔌 Testing LLM connection...")
        
        try:
            await self.ai_service._ensure_provider()
            print("✅ Provider initialized successfully")
            return True
        except Exception as e:
            print(f"❌ Connection failed: {e}")
            return False
    
    async def test_simple_query(self, query: str = "Привет, как дела?"):
        """Test simple query to LLM"""
        print(f"\n📝 Testing query: '{query}'")
        print("-" * 50)
        
        # Create a simple prompt
        prompt = Prompt(
            name="test_prompt",
            description="Simple test prompt",
            content="Ответь кратко на вопрос пользователя."
        )
        
        messages = [{"role": "user", "content": query}]
        
        try:
            # Test generate_response
            response = await self.ai_service.generate_response(messages, prompt)
            
            print("🤖 LLM Response:")
            if isinstance(response, dict):
                print(f"   Text: {response.get('text', 'No text field')}")
                print(f"   Action: {response.get('action', 'No action field')}")
                print(f"   Confidence: {response.get('confidence', 'No confidence field')}")
            else:
                print(f"   Response: {response}")
            
            return True
            
        except Exception as e:
            print(f"❌ Query failed: {e}")
            return False
    
    async def test_classification_query(self, query: str = "Найди красные кроссовки до 5000 рублей"):
        """Test classification query"""
        print(f"\n🎯 Testing classification: '{query}'")
        print("-" * 50)
        
        # Create classification prompt
        prompt = Prompt(
            name="classification_prompt",
            description="Classification test prompt",
            content="""ВАЖНО: ОТВЕЧАЙТЕ ТОЛЬКО ОДНИМ ВАЛИДНЫМ JSON-ОБЪЕКТОМ и НИЧЕГО БОЛЕЕ.
Строгое описание формата ответа:
{
  "intent": "navigate" | "list_sections" | "search_products" | "text_only",
  "slots": { ... } | null,
  "confidence": 0.0-1.0
}

Правила для intent = "search_products":
- slots ДОЛЖЕН содержать ключи: "keywords", "item_name", "price_min", "price_max", "color", "limit".
- Типы: "keywords": string|null, "item_name": string|null, "price_min": float|null, "price_max": float|null, "color": string|null, "limit": int|null.
- Цены указывайте в рублях как float (например 0.0, 3000.0). Если указан только один предел — используйте его как price_max и price_min=0.0.
- Если пользователь указал количество результатов ("покажи 5"), заполните "limit" как int."""
        )
        
        messages = [{"role": "user", "content": query}]
        
        try:
            # Test classify_query
            result = await self.ai_service.classify_query(messages, prompt)
            
            print("🎯 Classification Result:")
            print(f"   Intent: {result.get('intent', 'No intent field')}")
            print(f"   Confidence: {result.get('confidence', 'No confidence field')}")
            
            if result.get('slots'):
                print(f"   Slots:")
                for key, value in result['slots'].items():
                    print(f"     • {key}: {value}")
            else:
                print(f"   Slots: None")
            
            return True
            
        except Exception as e:
            print(f"❌ Classification failed: {e}")
            return False
    
    async def test_multiple_queries(self):
        """Test multiple different queries"""
        print(f"\n🔄 Testing multiple queries...")
        print("=" * 60)
        
        test_queries = [
            "Привет, как дела?",
            "Найди красные кроссовки до 5000 рублей",
            "Покажи раздел обувь",
            "Сколько стоит доставка?",
            "Покажи 5 ноутбуков",
            "Перейди в каталог товаров"
        ]
        
        results = []
        
        for i, query in enumerate(test_queries, 1):
            print(f"\n📝 Query {i}: '{query}'")
            print("-" * 40)
            
            try:
                # Test both classification and generation
                prompt = Prompt(
                    name="test_prompt",
                    description="Test prompt",
                    content="Ответь кратко на вопрос пользователя."
                )
                
                messages = [{"role": "user", "content": query}]
                
                # Generate response
                response = await self.ai_service.generate_response(messages, prompt)
                
                if isinstance(response, dict):
                    text = response.get('text', 'No text')
                    print(f"🤖 Response: {text}")
                else:
                    print(f"🤖 Response: {response}")
                
                results.append({"query": query, "success": True})
                
            except Exception as e:
                print(f"❌ Failed: {e}")
                results.append({"query": query, "success": False, "error": str(e)})
        
        # Summary
        print(f"\n📊 SUMMARY:")
        successful = sum(1 for r in results if r["success"])
        print(f"   Total queries: {len(results)}")
        print(f"   Successful: {successful}")
        print(f"   Failed: {len(results) - successful}")
        print(f"   Success rate: {(successful/len(results)*100):.1f}%")
        
        return results


async def main():
    """Main test function"""
    print("🚀 LLM Connection Tester")
    print("=" * 50)
    
    # Check for .env file
    env_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), ".env")
    if os.path.exists(env_path):
        print(f"✅ Found .env file: {env_path}")
        print(f"YANDEX_GPT_API_KEY: {os.environ.get('YANDEX_GPT_API_KEY')}")
        print(f"YANDEX_GPT_FOLDER_ID: {os.environ.get('YANDEX_GPT_FOLDER_ID')}")
        print(f"YANDEX_GPT_MODEL: {os.environ.get('YANDEX_GPT_MODEL')}")
    else:
        print(f"⚠️  No .env file found at: {env_path}")
        print("💡 Create .env file from env.example template")
        print("💡 Or set environment variables directly")
        print("💡 See ENV_SETUP_INSTRUCTIONS.md for details")
    
    print()
    
    tester = LLMTester()
    
    # Test 1: Basic connection
    connection_ok = await tester.test_basic_connection()
    
    if not connection_ok:
        print("\n❌ Cannot proceed without connection")
        return
    
    # Test 2: Simple query
    await tester.test_simple_query("Привет! Как дела?")
    
    # Test 3: Classification query
    await tester.test_classification_query("Найди синие джинсы размер 32 до 3000 рублей")
    
    # Test 4: Multiple queries
    await tester.test_multiple_queries()
    
    print("\n🎉 Testing completed!")
    print("=" * 50)


def run_interactive_mode():
    """Run in interactive mode for custom queries"""
    print("\n🎮 INTERACTIVE MODE")
    print("=" * 50)
    print("Enter your queries (type 'quit' to exit):")
    
    async def interactive_loop():
        tester = LLMTester()
        
        while True:
            try:
                query = input("\n📝 Your query: ").strip()
                
                if query.lower() in ['quit', 'exit', 'q']:
                    print("👋 Goodbye!")
                    break
                
                if not query:
                    continue
                
                print(f"\n🔄 Testing: '{query}'")
                print("-" * 40)
                
                # Test the query
                prompt = Prompt(
                    name="interactive_prompt",
                    description="Interactive test prompt",
                    content="Ответь кратко на вопрос пользователя."
                )
                
                messages = [{"role": "user", "content": query}]
                
                try:
                    response = await tester.ai_service.generate_response(messages, prompt)
                    
                    if isinstance(response, dict):
                        text = response.get('text', 'No text')
                        print(f"🤖 Response: {text}")
                    else:
                        print(f"🤖 Response: {response}")
                        
                except Exception as e:
                    print(f"❌ Error: {e}")
                    
            except KeyboardInterrupt:
                print("\n👋 Goodbye!")
                break
            except Exception as e:
                print(f"❌ Unexpected error: {e}")
    
    asyncio.run(interactive_loop())


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="LLM Connection Tester")
    parser.add_argument("--interactive", "-i", action="store_true", 
                       help="Run in interactive mode")
    parser.add_argument("--query", "-q", type=str, 
                       help="Test specific query")
    
    args = parser.parse_args()
    
    if args.interactive:
        run_interactive_mode()
    elif args.query:
        async def test_single_query():
            tester = LLMTester()
            await tester.test_simple_query(args.query)
        asyncio.run(test_single_query())
    else:
        asyncio.run(main())
