# VEYRA

Система оценки кредитного риска физических лиц на базе моделей машинного обучения с интерпретацией прогнозов через SHAP, поиском по нормативным документам (RAG) и подключением локальных LLM через Ollama.

## Назначение и возможности

VEYRA предназначена для оценки вероятности дефолта заёмщика (Probability of Default, PD) и поддержки решений кредитного андеррайтинга.

Основные функции:
- **Индивидуальный скоринг** — расчёт вероятности дефолта по анкете заёмщика (23 исходных и 6 вычисляемых признаков), определение категории риска (`Низкий`, `Средний`, `Высокий`) и локальных факторов влияния SHAP.
- **Пакетная обработка CSV** — массовая оценка реестров заёмщиков с выгрузкой результатов и рекомендаций в CSV.
- **Аналитика моделей** — сравнение метрик CatBoost, Random Forest и Logistic Regression, ROC-кривых, матриц ошибок и глобальной важности признаков (SHAP).
- **История оценок** — журнал скоринговых расчётов с поиском, фильтрацией по уровню риска, просмотром SHAP-разложения и экспортом в CSV.
- **База знаний (RAG)** — загрузка документов (PDF, DOCX, TXT, MD), разбиение на фрагменты и поиск по косинусному сходству (TF-IDF).
- **AI-ассистент** — диалоговый разбор заявок и вопросов по кредитному риску с передачей ML/SHAP-контекста и фрагментов из базы знаний. При недоступности Ollama используется встроенный резервный обработчик (`VEYRA Expert Engine`).
- **Настройки** — управление порогами риска, основной моделью скоринга и параметрами подключения Ollama.

## Используемые технологии

### Frontend
- React 18, TypeScript
- Vite 6
- Tailwind CSS
- Recharts, Three.js, Lucide React

### Backend и ML
- Python 3.10+, FastAPI, Uvicorn
- CatBoost, scikit-learn, SHAP
- pandas, numpy, joblib
- pypdf, python-docx, httpx
- SQLite 3 (режим WAL)

### Локальная LLM
- Ollama API (по умолчанию `qwen2.5:1.5b`)

## Структура проекта

```text
VEYRA/
├── backend/
│   ├── api/
│   │   └── routes.py              # REST API (/api/*)
│   ├── database/
│   │   └── db.py                  # Инициализация и подключение к SQLite
│   ├── ml/
│   │   ├── models/scorer.py       # Инференс моделей и расчёт SHAP
│   │   └── training/train_models.py # Обучение моделей и сохранение метрик
│   ├── ollama/
│   │   └── client.py              # Клиент Ollama и резервный обработчик
│   ├── rag/
│   │   └── rag_engine.py          # Извлечение текста и TF-IDF поиск
│   ├── Dockerfile                 # Образ backend (FastAPI + ML)
│   └── main.py                    # Точка входа FastAPI
├── frontend/
│   ├── src/
│   │   ├── components/            # Navbar, EvaluationModal, HeroMetallicObject
│   │   ├── pages/                 # Страницы приложения (7 вкладок)
│   │   ├── services/api.ts        # HTTP-клиент API
│   │   ├── types/index.ts         # TypeScript-типы
│   │   ├── App.tsx
│   │   ├── index.css
│   │   └── main.tsx
│   ├── Dockerfile                 # Образ frontend (сборка Vite + Nginx)
│   ├── nginx.conf                 # Конфигурация Nginx и прокси /api -> backend:8000
│   ├── index.html
│   ├── package.json
│   ├── tailwind.config.js
│   └── vite.config.ts
├── artifacts/
│   ├── models/                    # Сериализованные модели (.joblib, .cbm) и SHAP explainer
│   └── metrics/                   # Метрики, ROC-кривые, матрицы ошибок, feature_names.json
├── data/
│   ├── raw/                       # Исходный датасет UCI Credit Card
│   ├── processed/                 # Очищенный датасет и тестовая выборка
│   └── veyra.db                   # База данных SQLite
├── documents/                     # Предустановленные документы базы знаний
├── docs/                          # Дополнительная документация проекта
├── scripts/                       # Скрипты загрузки датасета и генерации документов
├── tests/
│   └── test_backend.py            # Тесты REST API и подсистем
├── .env.example                   # Пример переменных окружения
├── docker-compose.yml
├── requirements.txt
├── start_backend.bat              # Запуск только backend (Windows)
├── start_frontend.bat             # Запуск только frontend (Windows)
├── start_dev.bat                  # Одновременный запуск backend и frontend
└── start_server.bat               # Запуск FastAPI со статикой из frontend/dist
```

## Требования к запуску

- Python 3.10 или выше
- Node.js 18 или выше и npm (для сборки и запуска frontend в dev-режиме)
- Опционально: Ollama (для генеративных ответов AI-ассистента) или Docker / Docker Compose

## Установка

1. Перейдите в корневую директорию проекта (`VEYRA`).
2. Создайте и активируйте виртуальное окружение (при необходимости), затем установите Python-зависимости:
   ```bash
   pip install -r requirements.txt
   ```
3. Установите зависимости frontend:
   ```bash
   cd frontend
   npm install
   ```
4. При необходимости скопируйте `.env.example` в `.env` и задайте нужные параметры:
   ```env
   HOST=127.0.0.1
   PORT=8000
   THRESHOLD_LOW=0.20
   THRESHOLD_HIGH=0.45
   PRIMARY_MODEL=CatBoostClassifier
   OLLAMA_URL=http://127.0.0.1:11434
   OLLAMA_MODEL=qwen2.5:1.5b
   RAG_TOP_K=3
   ```

## Запуск Backend и Frontend

### Режим разработки (раздельный запуск)

В Windows можно использовать отдельные скрипты:
- `start_backend.bat` — проверяет зависимости и порт `8000`, запускает FastAPI на `http://127.0.0.1:8000`.
- `start_frontend.bat` — проверяет `node_modules` и порт `5173`, запускает Vite Dev Server на `http://localhost:5173`.
- `start_dev.bat` — запускает оба сервера в отдельных окнах консоли.

Либо вручную из терминала:

```bash
# Терминал 1: Backend
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload

# Терминал 2: Frontend
cd frontend
npm run dev
```

В dev-режиме Vite проксирует запросы `/api/*` на `http://127.0.0.1:8000` (настроено в `frontend/vite.config.ts`). Документация Swagger доступна по адресу `http://127.0.0.1:8000/docs`.

### Production-режим (один сервер)

1. Соберите frontend:
   ```bash
   cd frontend
   npm run build
   ```
2. Запустите `start_server.bat` или команду:
   ```bash
   python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
   ```
FastAPI автоматически раздаёт собранный бандл из `frontend/dist` по адресу `http://127.0.0.1:8000`.

### Запуск через Docker

Frontend и backend вынесены в отдельные сервисы (`frontend` на порту `5173` и `backend` на порту `8000`) и могут запускаться независимо друг от друга:

```bash
# Собрать и запустить оба сервиса
docker compose up -d --build

# Запустить только backend (http://127.0.0.1:8000)
docker compose up -d --build backend

# Запустить только frontend (http://localhost:5173)
docker compose up -d --build frontend

# Остановить отдельный сервис
docker compose stop backend
docker compose stop frontend
```

Для запуска вместе с контейнером Ollama:

```bash
OLLAMA_URL=http://ollama:11434 docker compose --profile with-ollama up -d --build
```

## База данных

Используется встроенная БД SQLite (`data/veyra.db`) в режиме `WAL`. Внешняя СУБД не требуется.

При старте `backend/main.py` вызывает `init_db()` из `backend/database/db.py`, который создаёт таблицы при их отсутствии:
- `evaluations` — история скоринговых оценок (заявка, параметры клиента, PD, категория риска, модель, входные данные JSON, SHAP-факторы JSON, заключение).
- `documents` — метаданные загруженных документов базы знаний.
- `document_chunks` — фрагменты текста документов с внешним ключом на `documents`.
- `settings` — конфигурация системы (`threshold_low`, `threshold_high`, `primary_model`, `ollama_url`, `ollama_model`, `rag_top_k`).

Если таблица `evaluations` пуста, автоматически загружаются первые 25 записей из `data/processed/sample_test_clients.csv`.

## Подключение Ollama

1. Запустите локальный сервер Ollama:
   ```bash
   ollama serve
   ```
2. Загрузите модель (по умолчанию используется `qwen2.5:1.5b`):
   ```bash
   ollama pull qwen2.5:1.5b
   ```
3. Адрес сервера и модель можно изменить в интерфейсе на вкладке «Настройки» (или через переменные окружения `OLLAMA_URL`, `OLLAMA_MODEL`).

При проверке состояния (`GET {ollama_url}/api/tags`) embedding-модели автоматически отфильтровываются от чат-моделей. Если сервис Ollama недоступен, ассистент переключается на встроенный обработчик `VEYRA Expert Engine`, который формирует ответы по SHAP-факторам и фрагментам RAG.

## Особенности реализации

### Датасет и признаки
Обучение выполнено на наборе данных **UCI Default of Credit Card Clients** (30 000 записей, доля дефолтов — 22.12%, разбиение 80/20 со стратификацией, `random_state=42`).

Помимо 23 исходных атрибутов (`LIMIT_BAL`, `SEX`, `EDUCATION`, `MARRIAGE`, `AGE`, `PAY_0`–`PAY_6`, `BILL_AMT1`–`BILL_AMT6`, `PAY_AMT1`–`PAY_AMT6`), в `train_models.py` и `scorer.py` рассчитываются 6 дополнительных признаков:
- `UTILIZATION_RATE` — отношение последнего счёта к кредитному лимиту;
- `AVG_BILL_AMT` — средний размер выставленного счёта за 6 месяцев;
- `AVG_PAY_AMT` — средний размер платежа за 6 месяцев;
- `PAY_TO_BILL_RATIO` — отношение последнего платежа к последнему счёту;
- `MAX_DELAY` — максимальная просрочка за 6 месяцев;
- `BILL_GROWTH` — изменение задолженности за период относительно лимита.

### Модели и метрики (тестовая выборка, 6 000 записей)

| Модель | ROC-AUC | Recall (Дефолт) | Precision | F1-Score | Accuracy |
| :--- | :---: | :---: | :---: | :---: | :---: |
| CatBoostClassifier *(основная)* | 0.7782 | 62.09% | 46.45% | 0.5314 | 75.78% |
| Random Forest | 0.7769 | 57.05% | 51.11% | 0.5392 | 78.43% |
| Logistic Regression | 0.7252 | 63.30% | 41.96% | 0.5047 | 72.52% |

Для переобучения моделей и пересчёта артефактов используется скрипт `backend/ml/training/train_models.py`.

### Интерпретация (SHAP) и зоны риска
- Для `CatBoostClassifier` локальный вклад топ-10 признаков рассчитывается через `shap.TreeExplainer` (`artifacts/models/shap_explainer.joblib`). Для других моделей применяется упрощённая эвристика `_fallback_shap`.
- По умолчанию пороги риска: `PD < 0.20` — низкий, `0.20 <= PD < 0.45` — средний, `PD >= 0.45` — высокий. Пороги настраиваются в разделе «Настройки».

### Поиск по базе знаний (RAG)
В `backend/rag/rag_engine.py` текст из PDF, DOCX, TXT и MD разбивается на фрагменты по 500 символов с перекрытием 80 символов, после чего строится TF-IDF индекс (`max_features=5000`, `ngram_range=(1, 2)`) и выполняется ранжирование по косинусному сходству с порогом `0.04`. Предустановленные документы расположены в `documents/`.

## Тестирование

Запуск автотестов backend (из корня проекта `VEYRA`):

```bash
python tests/test_backend.py
```

Проверяются эндпоинты `/api/system/status`, `/api/dashboard/stats`, `/api/models/analytics`, `/api/scoring/predict`, `/api/history`, а также поиск `rag_engine.query`.
