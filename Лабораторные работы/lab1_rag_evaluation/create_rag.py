import psycopg2
import requests

OLLAMA_URL = "http://localhost:11434"
EMBED_MODEL = "qwen3-embedding:0.6b"

DB_CONFIG = dict(
    host="localhost",
    port=5433,
    dbname="ragdb",
    user="raguser",
    password="password",
)

def get_embedding(text: str):
    resp = requests.post(
        f"{OLLAMA_URL}/api/embeddings",
        json={"model": EMBED_MODEL, "prompt": text}
    )
    resp.raise_for_status()
    return resp.json()["embedding"]

def chunk_text(text: str, chunk_size: int = 150, overlap: int = 30):
    words = text.replace("\n", " ").split()
    start = 0
    while start < len(words):
        end = start + chunk_size
        chunk = " ".join(words[start:end])
        yield chunk
        if end >= len(words):
            break
        start += (chunk_size - overlap)

def index_document(title: str, content: str):
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()

    for chunk in chunk_text(content):
        emb = get_embedding(chunk)
        emb_str = "[" + ",".join(str(x) for x in emb) + "]"
        cur.execute(
            """
            INSERT INTO documents (title, content, embedding)
            VALUES (%s, %s, %s::vector)
            """,
            (title, chunk, emb_str)
        )
    conn.commit()
    cur.close()
    conn.close()
    print(f"Документ '{title}' успешно проиндексирован.")

if __name__ == "__main__":
    KNOWLEDGE_BASE = [
        {
            "title": "Принципы работы криптографических RNG и PRNG в играх",
            "content": """
            В разработке интерактивных систем и виртуальных казино используются два основных типа генераторов случайных чисел: 
            Псевдослучайные генераторы (PRNG) и Криптографически стойкие генераторы (CSPRNG).
            PRNG, такие как 'Вихрь Мерсенна' (Mersenne Twister / MT19937), обеспечивают высочайшую скорость работы и равномерное распределение, 
            но являются предсказуемыми, если злоумышленник узнает внутреннее состояние генератора (seed).
            Для ответственных систем применяются алгоритмы CSPRNG, использующие аппаратную энтропию (шумы процессора, тайминги ввода), 
            или алгоритмы на базе шифров AES-CTR и ChaCha20. 
            Сертификация RNG требует прохождения тестов Dieharder и NIST SP 800-22 для подтверждения отсутствия закономерностей в выпадающих числах.
            """
        },
        {
            "title": "Процедурная генерация подземелий и систем комнат",
            "content": """
            Алгоритмы процедурной генерации уровней (Procedural Content Generation, PCG) опираются на несколько базовых моделей:
            1. Волновое схлопывание функции (Wave Function Collapse, WFC) — алгоритм, создающий текстуры и 3D-уровни на основе набора правил соседства блоков.
            2. Деревья двоичного разбиения пространства (BSP Trees) — разбивают карту на прямоугольные зоны, где затем создаются комнаты и соединяющие их коридоры.
            3. Случайные метания (Random Walk) или 'Алгоритм пьяницы' — прокладывают хаотичные пути в сетке, образуя естественные пещеры и туннели.
            Движки вроде Unity используют сид (Seed) — числовую затравку, позволяющую полностью воссоздать сгенерированный мир по единому значению.
            """
        },
        {
            "title": "Психология UI/UX дизайна: премиальный стиль и бархатные тона",
            "content": """
            При создании премиальных интерфейсов (Luxury / VIP Style) ключевую роль играет подбор цветовой палитры и материалов.
            Глубокие бархатные и тёмно-фиолетовые оттенки (RGB #1A0933, #2B0038) ассоциируются с роскошью, приватностью и высоким статусом.
            Золотые акценты (градиенты от #FFD700 до #B8860B) привлекают внимание к ключевым элементам интерфейса: кнопкам действий, выигрышам и балансу.
            Для достижения эффекта дорогого интерактивного UI применяются мягкие тени (Drop Shadow), сглаженные шейдеры бликов (Shine Effect) 
            и анимированное свечение вдоль металлических рамок элементов.
            """
        },
        {
            "title": "Оптимизация производительности векторной графики и UI в Unity",
            "content": """
            Оптимизация интерфейсов в Unity при использовании материалов с высокими требованиями к графике включает несколько методик:
            - Canvas Splitting: разделение интерфейса на несколько Canvas (статичные элементы отдельно от частых обновлений), чтобы избежать перерасчёта всей геометрии (Rebatching).
            - Sprite Atlas: объединение множества мелких иконок и текстур в один атлас для уменьшения количества вызовов отрисовки (Draw Calls).
            - Шейдеры материалов: вместо применения тяжелых post-processing эффектов для свечения и размытия (Blur), используются легковесные UI-шейдеры, исполняемые на GPU.
            """
        }
    ]

    print("Запуск индексации документов в PostgreSQL...")
    for doc in KNOWLEDGE_BASE:
        index_document(doc["title"], doc["content"])
    print(" Все документы успешно загружены в RAG!")
