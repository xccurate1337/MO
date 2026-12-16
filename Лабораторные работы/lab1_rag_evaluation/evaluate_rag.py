import time
import requests
import psycopg2


DB_CONFIG = {
    "dbname": "ragdb",
    "user": "raguser",
    "password": "password",
    "host": "127.0.0.1",
    "port": 5434
}

OLLAMA_URL = "http://localhost:11434"
EMBED_MODEL = "nomic-embed-text"
LLM_MODEL = "ministral-3:3b"

TEST_QUESTIONS = [
    {"q": "Что такое переобучение модели?", "keywords": ["запомнил", "шум", "тренировочн", "overfitting", "ошибк"]},
    {"q": "Для чего данные разделяют на обучающую и тестовую выборки?", "keywords": ["проверк", "оценк", "обобщающ", "тест"]},
    {"q": "Что такое градиентный спуск?", "keywords": ["оптимизац", "минимум", "функц", "потерь", "градиент"]},
    {"q": "Что изучает машинное обучение?", "keywords": ["алгоритм", "обуч", "данн", "закономерн"]},
    {"q": "Чем отличается обучение с учителем от обучения без учителя?", "keywords": ["разметк", "ответ", "метк", "учител"]},
    {"q": "Что такое недообучение?", "keywords": ["прост", "подходи", "плохо", "underfitting"]},
    {"q": "Для чего применяется линейная регрессия?", "keywords": ["числен", "непрерывн", "предсказ"]},
    {"q": "Какая задача предсказывает дискретную категорию?", "keywords": ["классификац"]},
    {"q": "Что делает агент в обучении с подкреплением?", "keywords": ["среда", "наград", "действие", "поощрен"]},
    {"q": "Что такое обучающая выборка?", "keywords": ["набор", "данн", "обучен"]},
    {"q": "Для чего нужна тестовая выборка?", "keywords": ["оценк", "качеств", "точност", "неизвестн"]},
    {"q": "Что показывает градиент в функции потерь?", "keywords": ["направлен", "рост", "быстр", "возрастан"]},
    {"q": "Приведите пример задачи для обучения без учителя.", "keywords": ["кластеризац", "снижен", "размерност"]},
    {"q": "Что такое Overfitting?", "keywords": ["переобучен", "запомн", "шум"]},
    {"q": "В чем главное отличие классификации от регрессии?", "keywords": ["дискретн", "непрерывн", "число", "категор"]},
    
    {"q": "Какая архитектура у трансформера GPT-4?", "keywords": ["нет", "не упоминается", "не указано", "отсутствует", "не знаю"]},
    {"q": "Что такое нейронные сети свертки CNN?", "keywords": ["нет", "не упоминается", "не указано", "отсутствует", "не знаю"]},
    {"q": "Как работает алгоритм случайного леса Random Forest?", "keywords": ["нет", "не упоминается", "не указано", "отсутствует", "не знаю"]},
    {"q": "Сколько стоит подписка на ChatGPT?", "keywords": ["нет", "не упоминается", "не указано", "отсутствует", "не знаю"]},
    {"q": "Что такое метод опорных векторов SVM?", "keywords": ["нет", "не упоминается", "не указано", "отсутствует", "не знаю"]}
]

def get_embedding(text: str):
    response = requests.post(
        f"{OLLAMA_URL}/api/embeddings",
        json={"model": EMBED_MODEL, "prompt": text}
    )
    return response.json()["embedding"]

def generate_answer(question: str, context: str):
    system_prompt = (
        "Отвечай на вопрос ТОЛЬКО на основе предоставленного контекста. "
        "Если информации в контексте нет, напиши: 'В предоставленном тексте нет ответа на данный вопрос.'"
    )
    user_prompt = f"Контекст:\n{context}\n\nВопрос: {question}"

    response = requests.post(
        f"{OLLAMA_URL}/api/generate",
        json={
            "model": LLM_MODEL,
            "system": system_prompt,
            "prompt": user_prompt,
            "stream": False
        }
    )
    return response.json()["response"]

def search_chunks(cursor, query_vector, top_k):
    vector_str = f"[{','.join(map(str, query_vector))}]"
    cursor.execute(
        "SELECT id, content FROM documents ORDER BY embedding <=> %s::vector LIMIT %s;",
        (vector_str, top_k)
    )
    return cursor.fetchall()

def evaluate_top_k(top_k):
    conn = psycopg2.connect(**DB_CONFIG)
    cursor = conn.cursor()

    total_time = 0.0
    correct_count = 0

    print(f"\n==========================================")
    print(f"       ЗАПУСК ТЕСТА ДЛЯ TOP-K = {top_k}")
    print(f"==========================================")

    for item in TEST_QUESTIONS:
        q_text = item["q"]
        keywords = item["keywords"]

        start_time = time.time()

        q_vector = get_embedding(q_text)
        retrieved_rows = search_chunks(cursor, q_vector, top_k)
        
        context_blocks = [row[1] for row in retrieved_rows]
        source_ids = [str(row[0]) for row in retrieved_rows]
        context_str = "\n---\n".join(context_blocks)

        answer = generate_answer(q_text, context_str)

        elapsed = time.time() - start_time
        total_time += elapsed

        is_correct = any(kw.lower() in answer.lower() for kw in keywords)
        if is_correct:
            correct_count += 1

        print(f"\nВопрос: {q_text}")
        print(f"Источники: Chunk #{', Chunk #'.join(source_ids)}")
        print(f"Ответ RAG: {answer.strip()}")
        print(f"Score: {1.0 if is_correct else 0.0:.2f}")
        print(f"Time: {elapsed:.2f} sec")
        print("-" * 50)

    avg_score = correct_count / len(TEST_QUESTIONS)
    avg_time = total_time / len(TEST_QUESTIONS)

    cursor.close()
    conn.close()

    print(f"\n=== ИТОГО (Top-K = {top_k}) ===")
    print(f"Средний score: {avg_score:.2f}")
    print(f"Среднее время: {avg_time:.2f} sec")

    return avg_score, avg_time

if __name__ == "__main__":
    for k in [1, 3, 5, 10]:
        evaluate_top_k(k)
