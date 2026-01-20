import requests

api_key = "sk-505c485aec97486196932367a798655f"
headers = {"Authorization": f"Bearer {api_key}"}

# Test 1: Chat endpoint (работает)
chat_url = "https://api.deepseek.com/chat/completions"
chat_data = {
    "model": "deepseek-chat",
    "messages": [{"role": "user", "content": "привет"}]
}

print("Тест Chat API:")
try:
    r = requests.post(chat_url, json=chat_data, headers=headers, timeout=10)
    print(f"  Chat статус: {r.status_code}")
except Exception as e:
    print(f"  Chat ошибка: {e}")

# Test 2: Embedding endpoint (проблема)
embed_url = "https://api.deepseek.com/embeddings"
embed_data = {
    "model": "text-embedding-3-small",
    "input": ["тест"]
}

print("\nТест Embedding API:")
try:
    r = requests.post(embed_url, json=embed_data, headers=headers, timeout=10)
    print(f"  Embed статус: {r.status_code}")
    print(f"  Ответ: {r.text[:200]}")
except Exception as e:
    print(f"  Embed ошибка: {e}")