import sys
import psycopg2
import requests

OLLAMA_URL = "http://localhost:11434"
EMBED_MODEL = "qwen3-embedding:0.6b"
CHAT_MODEL = "ministral-3:3b"

DB_CONFIG = dict(
    host="localhost",
    port=5433,
    dbname="ragdb",
    user="raguser",
    password="password",
    options="-c client_encoding=UTF8",
)

def get_embedding(text: str):
    resp = requests.post(
        f"{OLLAMA_URL}/api/embeddings",
        json={"model": EMBED_MODEL, "prompt": text}
    )
    resp.raise_for_status()
    return resp.json()["embedding"]

def retrieve_context(question: str, k: int = 3):
    emb = get_embedding(question)
    emb_str = "[" + ",".join(str(x) for x in emb) + "]"

    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT title, content
        FROM documents
        ORDER BY embedding <-> %s::vector
        LIMIT %s
        """,
        (emb_str, k)
    )
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows

def build_prompt(question: str, context_rows):
    context_blocks = []
    for title, content in context_rows:
        context_blocks.append(f"Источник [{title}]:\n{content.strip()}\n")
    context_text = "\n".join(context_blocks)

    system = (
        "Ты — эксперт-ассистент по технической документации. "
        "Отвечай на вопрос пользователя строго и подробно на основе предоставленного контекста. "
        "Если информации в контексте недостаточно, прямо скажи, что в базе знаний нет такого ответа."
    )

    user = f"""
Контекст из базы знаний:
{context_text}

Вопрос пользователя:
{question}
"""
    return system, user

def ask_ollama(system: str, user: str) -> str:
    resp = requests.post(
        f"{OLLAMA_URL}/api/chat",
        json={
            "model": CHAT_MODEL,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "options": {
                "temperature": 0.2
            },
            "stream": False,
        }
    )
    resp.raise_for_status()
    return resp.json()["message"]["content"]

def rag_answer(question: str) -> str:
    context_rows = retrieve_context(question, k=3)
    system, user = build_prompt(question, context_rows)
    return ask_ollama(system, user)

if __name__ == "__main__":
    if len(sys.argv) > 1:
        q = " ".join(sys.argv[1:])
    else:
        q = input("Введите ваш вопрос: ")

    print("\n" + "=" * 60)
    print("Вопрос:", q)
    print("-" * 60)
    answer = rag_answer(q)
    print("Ответ Ministral-3:\n")
    print(answer)
