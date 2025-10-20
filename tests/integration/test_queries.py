"""
Test queries for AI classification testing
You can easily modify these queries to test different scenarios
"""

# 🎯 QUERIES FOR TESTING CLASSIFICATION
# Modify this list to test your own queries

TEST_QUERIES = [
    "носок", 
    "необычный носок",  # → не находит ничего 
    "теплые носки с рисунком",  #→ не находит похожие товары
    "подбери товары для помещения", # отвечает "ничего не найдено" вместо выдачи релевантных товаров
    "Мне нужна посуда для ужина", # выдаёт "ничего не найдено", хотя есть подходящие товары
    "Покажи что-нибудь для кухни", # показывает "Диффузор Сласти"
    "Большая сковорода", # отвечает что нет, вместо предложения альтернатив
    "белую постель", # не находит белые товары (не учитывает склонения)
    "плет", "плеттт", # не распознаются как "пледы"
    "фужеры или бокалы", # показывает не все схожие товары
    "Что ещё докупить к этому набору?", # просит уточнить, что в наборе
]



TEST_QUERIES_1 = [
    # Product search queries
    "Найди красные кроссовки до 5000 рублей",
    "Хочу купить телефон Samsung Galaxy",
    "Покажи ноутбуки Dell с видеокартой RTX",
    "Ищу платье для свадьбы размер M",
    "Найди товары со скидкой 50%",
    "Покажи кроссовки Nike размер 42",
    "Хочу купить iPhone 15 Pro Max",
    "Найди белые кроссовки Adidas",
    
    # Navigation queries
    "Покажи раздел обувь",
    "Перейди в категорию электроника",
    "Открой каталог одежды",
    "Покажи все разделы",
    "Навигация по сайту",
    "Какие есть категории товаров?",
    
    # Information queries
    "Сколько стоит доставка?",
    "Какие способы оплаты?",
    "Как оформить заказ?",
    "Как вернуть товар?",
    "Помоги с выбором",
    "Что такое гарантия?",
    "Как связаться с поддержкой?",
    "Какие акции сейчас?",
    
    # Mixed queries
    "Покажи акции на обувь",
    "Найди дешевые телефоны",
    "Хочу купить что-то для дома",
    "Помоги выбрать подарок",
    "Покажи популярные товары",
    "Найди товары в рассрочку",
    
    # Edge cases
    "Привет",
    "Спасибо",
    "Пока",
    "Что это?",
    "Не понимаю",
    "Помогите",
    
    # English queries (if supported)
    "Find red sneakers under 5000 rubles",
    "Show me electronics section",
    "How much is shipping?",
    "I want to buy iPhone",
]

# 🎯 EXPECTED CLASSIFICATION RESULTS
# You can modify these to match your expected outcomes
EXPECTED_RESULTS = {
    # Search queries should be classified as "search_products"
    "search_keywords": ["найди", "купить", "хочу", "ищу", "покажи", "find", "buy", "want"],
    "search_intent": "search_products",
    
    # Navigation queries should be classified as "navigate"
    "navigate_keywords": ["покажи раздел", "перейди", "открой", "каталог", "категория", "show section", "navigate"],
    "navigate_intent": "navigate",
    
    # Information queries should be classified as "get_info"
    "info_keywords": ["сколько", "как", "что", "помоги", "способы", "how", "what", "help"],
    "info_intent": "get_info",
    
    # Greeting queries should be classified as "greeting"
    "greeting_keywords": ["привет", "спасибо", "пока", "hello", "thanks", "bye"],
    "greeting_intent": "greeting",
}

# 🎯 MOCK RESPONSES FOR TESTING
# These simulate different AI provider responses
MOCK_RESPONSES = {
    "search_products": {
        "intent": "search_products",
        "slots": {
            "keywords": "товар",
            "category": "обувь",
            "price_max": 5000,
            "brand": "Nike"
        },
        "confidence": 0.9
    },
    
    "navigate": {
        "intent": "navigate", 
        "slots": {
            "section": "обувь",
            "category": "каталог"
        },
        "confidence": 0.85
    },
    
    "get_info": {
        "intent": "get_info",
        "slots": {
            "topic": "доставка",
            "question_type": "price"
        },
        "confidence": 0.8
    },
    
    "greeting": {
        "intent": "greeting",
        "slots": None,
        "confidence": 0.7
    },
    
    "unknown": {
        "intent": "unknown",
        "slots": None,
        "confidence": 0.0
    }
}

# 🎯 QUERY CATEGORIES FOR ORGANIZATION
QUERY_CATEGORIES = {
    "product_search": [
        "Найди красные кроссовки до 5000 рублей",
        "Хочу купить телефон Samsung Galaxy",
        "Покажи ноутбуки Dell с видеокартой RTX",
        "Ищу платье для свадьбы размер M",
    ],
    
    "navigation": [
        "Покажи раздел обувь",
        "Перейди в категорию электроника", 
        "Открой каталог одежды",
        "Покажи все разделы",
    ],
    
    "information": [
        "Сколько стоит доставка?",
        "Какие способы оплаты?",
        "Как оформить заказ?",
        "Как вернуть товар?",
    ],
    
    "greetings": [
        "Привет",
        "Спасибо", 
        "Пока",
        "Помогите",
    ]
}

# 🎯 HELPER FUNCTIONS
def get_queries_by_category(category: str) -> list:
    """Get queries by category"""
    return QUERY_CATEGORIES.get(category, [])

def get_all_categories() -> list:
    """Get all available categories"""
    return list(QUERY_CATEGORIES.keys())

def get_random_query() -> str:
    """Get a random query for testing"""
    import random
    return random.choice(TEST_QUERIES)

def get_queries_count() -> int:
    """Get total number of test queries"""
    return len(TEST_QUERIES)

