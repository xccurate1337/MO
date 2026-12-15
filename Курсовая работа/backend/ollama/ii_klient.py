import os
import httpx
from typing import List, Dict, Any, Optional
from ..database.baza_dannyh import podklyuchenie_k_bd

DEFAULT_SYSTEM_PROMPT = """Ты — AI-ассистент системы VEYRA, специалист по оценке кредитных рисков и машинному обучению.

ПРАВИЛА ОБЩЕНИЯ:
1. Твой собеседник — сотрудник банка (кредитный аналитик / андеррайтер), а НЕ заёмщик. Никогда не обращайся к пользователю по имени заёмщика и не говори «ваша заявка» — всегда говори о заёмщике в третьем лице (например: «по заявке клиента...», «заёмщик демонстрирует...»).
2. Если пользователь просто общается на свободные темы (приветствие, «как дела?», шутки, общие вопросы о жизни, программировании, науке и т.д.) и не спрашивает про конкретную заявку или регламент — отвечай естественно и по делу, без навязывания банковских шаблонов.
3. Если предоставлен контекст оценки заёмщика (ML SCORES & SHAP), опирайся строго на реальные результаты моделей (CatBoost, Random Forest, Logistic Regression) и значения SHAP, не выдумывая цифры.
4. Положительные значения SHAP увеличивают кредитный риск, отрицательные — снижают риск.
5. Если предоставлен контекст из базы знаний (RAG), используй его как источник методик и стандартов.
6. Отвечай на русском языке, понятно и по делу.
"""


# Клиент для работы с локальным ИИ (Ollama) и запасным аналитическим движком
class ServisII:
    def __init__(self, base_url: Optional[str] = None):
        default_url = base_url or os.environ.get("OLLAMA_URL") or "http://127.0.0.1:11434"
        self.base_url = default_url.rstrip("/")

    def _poluchit_nastroiki_iz_bd(self) -> Dict[str, str]:
        try:
            conn = podklyuchenie_k_bd()
            cursor = conn.cursor()
            cursor.execute("SELECT key, value FROM settings")
            rows = dict(cursor.fetchall())
            conn.close()
            return rows
        except Exception:
            return {}

    def _opredelit_adres_ollama(self, settings: Dict[str, str]) -> str:
        env_url = os.environ.get("OLLAMA_URL", "").strip()
        db_url = settings.get("ollama_url", "").strip()
        # Переменная окружения переопределяет localhost из SQLite при запуске в контейнере
        if env_url and (not db_url or db_url.rstrip("/") in ("http://127.0.0.1:11434", "http://localhost:11434")):
            return env_url.rstrip("/")
        return (db_url or env_url or self.base_url).rstrip("/")

    # Проверка, запущена ли Ollama и какие модели доступны
    async def proverit_dostupnost_ii(self) -> Dict[str, Any]:
        """Проверяет доступность Ollama и разделяет чат- и embedding-модели."""
        settings = self._poluchit_nastroiki_iz_bd()
        url = self._opredelit_adres_ollama(settings)
        env_model = os.environ.get("OLLAMA_MODEL", "").strip() or "qwen2.5:1.5b"
        configured_model = settings.get("ollama_model", "").strip() or env_model

        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                res = await client.get(f"{url}/api/tags")
                if res.status_code == 200:
                    data = res.json()
                    all_raw_models = data.get("models", [])

                    chat_models = []
                    for m in all_raw_models:
                        name = m.get("name", "")
                        caps = m.get("capabilities", [])
                        is_embed = "embed" in name.lower() or (caps and "embedding" in caps and "completion" not in caps)
                        if not is_embed:
                            chat_models.append(name)

                    if configured_model and configured_model in chat_models and "embed" not in configured_model.lower():
                        active_model = configured_model
                    elif "qwen2.5:1.5b" in chat_models:
                        active_model = "qwen2.5:1.5b"
                    elif "ministral-3:3b" in chat_models:
                        active_model = "ministral-3:3b"
                    elif chat_models:
                        active_model = chat_models[0]
                    else:
                        active_model = env_model

                    return {
                        "is_online": True,
                        "url": url,
                        "models": chat_models,
                        "all_models": [m.get("name", "") for m in all_raw_models],
                        "active_model": active_model,
                        "message": f"Ollama подключена. Активная модель: {active_model}"
                    }
        except Exception:
            pass

        return {
            "is_online": False,
            "url": url,
            "models": [],
            "all_models": [],
            "active_model": None,
            "message": "Ollama сервер недоступен (активен VEYRA Expert Engine)"
        }

    # Генерация ответа ИИ-ассистента с учётом скоринга и базы знаний
    async def sgenerirovat_otvet_ii(
        self,
        messages: List[Dict[str, str]],
        ml_context: Optional[Dict[str, Any]] = None,
        rag_context: Optional[List[Dict[str, Any]]] = None,
        model_name: Optional[str] = None
    ) -> Dict[str, Any]:
        """Формирует ответ ассистента через Ollama или резервный обработчик."""
        health = await self.proverit_dostupnost_ii()
        target_model = model_name
        if not target_model or "embed" in str(target_model).lower():
            target_model = health.get("active_model") or os.environ.get("OLLAMA_MODEL", "qwen2.5:1.5b")

        augmented_prompt = ""

        if ml_context:
            augmented_prompt += "\n--- ДАННЫЕ ОЦЕНКИ ЗАЁМЩИКА ДЛЯ АНАЛИТИКА (ML SCORES & SHAP) ---\n"
            augmented_prompt += f"Проверяемый заёмщик (третье лицо, НЕ пользователь): {ml_context.get('borrower_name', 'Клиент')}\n"
            augmented_prompt += f"Модель ML: {ml_context.get('model_used', 'CatBoost')}\n"
            augmented_prompt += f"Вероятность дефолта: {ml_context.get('default_percentage', ml_context.get('default_probability', 0) * 100):.2f}%\n"
            augmented_prompt += f"Категория риска: {ml_context.get('risk_category', 'Средний')}\n"
            augmented_prompt += f"Рекомендация скоринга: {ml_context.get('recommendation', 'Анализ')}\n"

            shap_list = ml_context.get("shap_factors", [])
            if shap_list:
                augmented_prompt += "Ключевые факторы влияния (SHAP):\n"
                for factor in shap_list[:7]:
                    impact_str = f"+{factor['impact']:.4f} (увеличивает риск)" if factor["impact"] > 0 else f"{factor['impact']:.4f} (снижает риск)"
                    augmented_prompt += f"  - {factor.get('name', factor.get('feature'))}: значение={factor.get('value')}, вклад SHAP={impact_str}\n"
            augmented_prompt += "--------------------------------------------------\n"

        if rag_context:
            augmented_prompt += "\n--- ФРАГМЕНТЫ БАЗЫ ЗНАНИЙ (RAG CONTEXT) ---\n"
            for chunk in rag_context:
                augmented_prompt += f"Документ: {chunk.get('filename')} (фрагмент #{chunk.get('chunk_index')}):\n"
                augmented_prompt += f"{chunk.get('content')}\n\n"
            augmented_prompt += "-----------------------------------------------\n"

        if health["is_online"] and target_model:
            try:
                system_instruction = DEFAULT_SYSTEM_PROMPT
                if augmented_prompt:
                    system_instruction += f"\nАктуальный рабочий контекст:\n{augmented_prompt}"

                ollama_messages = [{"role": "system", "content": system_instruction}]
                ollama_messages.extend(messages)

                async with httpx.AsyncClient(timeout=90.0) as client:
                    is_free_chat = not ml_context and not rag_context
                    payload = {
                        "model": target_model,
                        "messages": ollama_messages,
                        "stream": False,
                        "options": {"temperature": 0.7 if is_free_chat else 0.35}
                    }
                    res = await client.post(f"{health['url']}/api/chat", json=payload)
                    if res.status_code == 200:
                        data = res.json()
                        content = data.get("message", {}).get("content", "")
                        return {
                            "response": content,
                            "model": target_model,
                            "source": "ollama",
                            "has_ml_context": bool(ml_context),
                            "rag_sources": [c.get("filename") for c in rag_context] if rag_context else []
                        }
                    print(f"Ollama API returned status {res.status_code}: {res.text}")
            except Exception as e:
                print(f"Ollama call failed: {e}, falling back to built-in expert engine")

        return self._rezervnyi_otvet(messages, ml_context, rag_context)

    # Запасной ответ по шаблону, если Ollama не отвечает
    def _rezervnyi_otvet(
        self,
        messages: List[Dict[str, str]],
        ml_context: Optional[Dict[str, Any]],
        rag_context: Optional[List[Dict[str, Any]]]
    ) -> Dict[str, Any]:
        """Формирует структурированный ответ при недоступности Ollama."""
        last_user_msg = messages[-1]["content"] if messages else ""
        query_lower = last_user_msg.lower()

        reply = ""
        rag_sources = [c.get("filename") for c in rag_context] if rag_context else []

        if ml_context:
            prob = ml_context.get("default_percentage", ml_context.get("default_probability", 0) * 100)
            risk = ml_context.get("risk_category", "Средний")
            model = ml_context.get("model_used", "CatBoostClassifier")
            shaps = ml_context.get("shap_factors", [])

            pos_shaps = [s for s in shaps if s.get("impact", 0) > 0]
            neg_shaps = [s for s in shaps if s.get("impact", 0) <= 0]

            reply += "### Аналитическое заключение VEYRA по заявке\n\n"
            reply += f"- **Использованная модель:** `{model}`\n"
            reply += f"- **Вероятность невозврата (дефолта):** `{prob:.2f}%`\n"
            reply += f"- **Категория риска:** **{risk} риск**\n\n"

            if risk == "Низкий":
                reply += "**Резюме:** Заёмщик демонстрирует высокую кредитную надёжность. Показатели платёжной дисциплины находятся в безопасной зоне.\n\n"
            elif risk == "Средний":
                reply += "**Резюме:** Заёмщик относится к категории умеренного риска (вероятность дефолта 20–45%). Рекомендуется запросить дополнительное подтверждение дохода или ограничить лимит.\n\n"
            else:
                reply += "**Резюме:** Высокий риск дефолта (> 45%). Выявлены негативные факторы платёжной дисциплины. Рекомендуется отказ или углублённый ручной андеррайтинг.\n\n"

            if pos_shaps:
                reply += "**Факторы, повышающие кредитный риск (SHAP):**\n"
                for s in pos_shaps[:3]:
                    reply += f"- **{s.get('name', s.get('feature'))}** (вклад: `+{s.get('impact', 0):.4f}`): значение `{s.get('value')}` повышает вероятность дефолта.\n"
                reply += "\n"

            if neg_shaps:
                reply += "**Факторы, снижающие кредитный риск (SHAP):**\n"
                for s in neg_shaps[:3]:
                    reply += f"- **{s.get('name', s.get('feature'))}** (вклад: `{s.get('impact', 0):.4f}`): значение `{s.get('value')}` снижает оценку риска.\n\n"

            if rag_context:
                reply += "**Нормативное обоснование (из Базы Знаний RAG):**\n"
                reply += f"> *{rag_context[0].get('content')[:250]}...*\n\n"
                reply += f"*(Источник: `{rag_context[0].get('filename')}`)*\n"
        elif "градиент" in query_lower or "спуск" in query_lower:
            reply = r"""### Градиентный спуск (Gradient Descent)

**Градиентный спуск** — базовый метод оптимизации первого порядка для поиска минимума функции потерь при обучении моделей.

#### 1. Основной принцип:
Параметры модели (веса $w$) обновляются в направлении, противоположном градиенту:
$$w_{t+1} = w_t - \eta \cdot \nabla L(w_t)$$
где $w_t$ — текущие веса, $\eta$ — шаг обучения, $\nabla L(w_t)$ — градиент функции потерь.

#### 2. Основные варианты:
1. **Batch Gradient Descent:** градиент вычисляется по всей выборке.
2. **Stochastic Gradient Descent (SGD):** шаг выполняется по одному примеру.
3. **Mini-batch Gradient Descent:** вычисление по небольшим пакетам (батчам).

#### 3. Применение в VEYRA:
- В **логистической регрессии** минимизируется бинарная кросс-энтропия (Log-Loss).
- В **CatBoost** используется градиентный бустинг над решающими деревьями, где каждое дерево приближает антиградиент функции потерь.
"""
        elif "catboost" in query_lower or "random forest" in query_lower or "модел" in query_lower:
            reply = """### Сравнение моделей машинного обучения в VEYRA

1. **CatBoostClassifier (Основная модель):**
   - Градиентный бустинг над симметричными решающими деревьями.
   - ROC-AUC: **0.7782**, Recall дефолтов: **62.09%**.
   - Устойчивая работа с табличными признаками без утечки целевой переменной.

2. **Random Forest Classifier:**
   - Ансамбль деревьев с бэггингом.
   - Accuracy: **78.43%**, Recall дефолтного класса: **57.05%**.

3. **Logistic Regression:**
   - Линейная модель (ROC-AUC **0.7252**), базовый интерпретируемый бенчмарк.
"""
        elif any(p in query_lower for p in ["как дела", "как ты", "как сам", "как настроение", "что нового"]):
            reply = (
                "Всё работает в штатном режиме, модели скоринга загружены и готовы к работе.\n\n"
                "Можем разобрать заявку заёмщика, метрики моделей или вопросы по базе знаний."
            )
        elif any(p in query_lower for p in ["привет", "здравствуй", "добрый день", "добрый вечер", "доброе утро", "хай", "ку"]):
            reply = (
                "Здравствуйте! Готов помочь с анализом скоринговых заявок, факторов SHAP, метрик ML и поиском по базе знаний."
            )
        elif any(p in query_lower for p in ["спасибо", "благодарю", "отлично", "круто", "супер"]):
            reply = "Пожалуйста! Если понадобятся дополнительные расчёты или пояснения, обращайтесь."
        elif any(p in query_lower for p in ["пока", "до свидания", "спокойной ночи"]):
            reply = "До связи! Удачной работы."
        elif any(p in query_lower for p in ["кто ты", "что умеешь", "что ты умеешь", "расскажи о себе"]):
            reply = (
                "Я AI-ассистент системы **VEYRA**. Помогаю с:\n"
                "- разбором скоринговых заявок и SHAP-факторов;\n"
                "- объяснением метрик и моделей ML (CatBoost, Random Forest, Logistic Regression);\n"
                "- поиском по документам в Базе знаний (RAG)."
            )
        elif rag_context:
            reply = "### Ответ на основе Базы Знаний (RAG)\n\n"
            for chunk in rag_context[:2]:
                reply += f"**Источник `{chunk.get('filename')}`:**\n"
                reply += f"> {chunk.get('content', '').strip()}\n\n"
        else:
            reply = (
                "Локальный сервер **Ollama** сейчас не запущен, поэтому активен встроенный режим **VEYRA Expert Engine** "
                "(разбор заявок, SHAP, метрик ML и поиск по базе знаний RAG).\n\n"
                "Для полноценных генеративных ответов запустите Ollama (например, `ollama serve` с моделью `qwen2.5:1.5b`)."
            )

        return {
            "response": reply,
            "model": "VEYRA-Expert-Engine",
            "source": "expert_engine",
            "has_ml_context": bool(ml_context),
            "rag_sources": rag_sources
        }


servis_ii = ServisII()
