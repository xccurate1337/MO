# Оценка качества RAG (1-я работа)

Здесь собраны скрипты и замеры из первой работы по оценке RAG-поиска на базе PostgreSQL + pgvector и Ollama.

## Что лежит в папке

- `init_rag.sql` — создание таблицы и расширения `vector` в базе.
- `create_rag_lab.py` / `create_rag.py` — загрузка и нарезка текста (`lecture.txt`, `lecture_large.txt`) на чанки с сохранением эмбеддингов.
- `rag_answer_lab.py` / `answer_rag.py` — быстрая проверка ответа модели по одному вопросу с нужным `Top-K`.
- `evaluate_rag.py` — прогон набора тестовых вопросов для `Top-K = 1, 3, 5, 10`.

## Как я запускал

1. Поднял PostgreSQL с `pgvector` и применил `init_rag.sql`, убедился что Ollama работает и скачана модель `nomic-embed-text`.
2. Установил зависимости из `requirements.txt`.
3. Проиндексировал лекцию с разными размерами чанков и перекрытием:

```bash
python create_rag_lab.py lecture.txt 400 50
python create_rag_lab.py lecture.txt 800 200
python create_rag_lab.py lecture.txt 1200 200
```

4. Для проверки одного вопроса использовал `python rag_answer_lab.py`, а для полного прогона и выгрузки CSV — `python evaluate_rag.py`.
