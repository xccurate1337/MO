import React, { useState, useEffect, useRef } from 'react';
import { Send, Trash2, Sparkles, FileText, BookOpen } from 'lucide-react';
import { api } from '../services/zaprosy_k_serveru';
import { ChatMessage, EvaluationItem, SystemStatus } from '../types';

interface StranitsaPomoshnikaProps {
  activeContext: EvaluationItem | null;
  onClearContext: () => void;
  status: SystemStatus | null;
}

export const StranitsaPomoshnika: React.FC<StranitsaPomoshnikaProps> = ({
  activeContext,
  onClearContext,
  status
}) => {
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: 'welcome',
      role: 'assistant',
      content: `Здравствуйте. Я AI-ассистент системы VEYRA.

Помогаю с разбором скоринговых заявок, анализом факторов SHAP (TreeExplainer), сравнением моделей ML (CatBoost, Random Forest, Logistic Regression) и поиском по базе нормативных документов.

Задайте вопрос или выберите готовый сценарий ниже.`,
      timestamp: new Date().toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' }),
      model: 'VEYRA Assistant'
    }
  ]);

  const [input, setInput] = useState('');
  const [isGenerating, setIsGenerating] = useState(false);
  const [chatModel, setChatModel] = useState<string>('qwen2.5:1.5b');
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const availableChatModels = (status?.ollama?.models || []).filter(
    m => !m.toLowerCase().includes('embed')
  );

  useEffect(() => {
    if (status?.ollama?.active_model && !status.ollama.active_model.toLowerCase().includes('embed')) {
      setChatModel(status.ollama.active_model);
    } else if (availableChatModels.length > 0) {
      setChatModel(availableChatModels[0]);
    }
  }, [status?.ollama?.active_model, status?.ollama?.models]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  useEffect(() => {
    if (activeContext) {
      const explainPrompt = `Объясни результат скоринга для заявки ${activeContext.application_id} (${activeContext.borrower_name}): вероятность дефолта ${activeContext.default_percentage}%, категория ${activeContext.risk_category} риск. Проанализируй ключевые SHAP-факторы и дай развёрнутое заключение андеррайтера.`;
      sendMessage(explainPrompt);
    }
  }, [activeContext]);

  const sendMessage = async (textToSend?: string) => {
    const text = textToSend || input;
    if (!text.trim() || isGenerating) return;

    const userMsg: ChatMessage = {
      id: Date.now().toString(),
      role: 'user',
      content: text,
      timestamp: new Date().toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' })
    };

    setMessages(prev => [...prev, userMsg]);
    if (!textToSend) setInput('');
    setIsGenerating(true);

    try {
      const historyPayload = [...messages, userMsg].map(m => ({
        role: m.role,
        content: m.content
      }));

      const res = await api.sendChatMessage(
        historyPayload,
        activeContext ? {
          application_id: activeContext.application_id,
          borrower_name: activeContext.borrower_name,
          default_percentage: activeContext.default_percentage,
          default_probability: activeContext.default_probability,
          risk_category: activeContext.risk_category,
          model_used: activeContext.model_used,
          recommendation: activeContext.decision_notes,
          shap_factors: activeContext.shap_factors
        } : null,
        chatModel
      );

      const aiMsg: ChatMessage = {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: res.response,
        timestamp: new Date().toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' }),
        model: res.model,
        rag_sources: res.rag_sources
      };

      setMessages(prev => [...prev, aiMsg]);
    } catch (err: any) {
      const errorMsg: ChatMessage = {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: `Ошибка связи с ассистентом: ${err.message || 'Сервер недоступен'}`,
        timestamp: new Date().toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' }),
        model: 'Система'
      };
      setMessages(prev => [...prev, errorMsg]);
    } finally {
      setIsGenerating(false);
    }
  };

  const handleClearChat = () => {
    setMessages([
      {
        id: 'welcome-new',
        role: 'assistant',
        content: 'Диалог очищен. Готов к новым вопросам по кредитному риску и моделям ML.',
        timestamp: new Date().toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' }),
        model: 'VEYRA Assistant'
      }
    ]);
  };

  const quickPrompts = [
    'Сравни CatBoost и Random Forest в кредитном скоринге',
    'Нормативы Базель II/III для вероятности дефолта (PD)',
    'Как интерпретировать положительные и отрицательные SHAP?',
    'Почему Recall дефолтного класса критичнее Accuracy?'
  ];

  return (
    <div className="max-w-[1360px] mx-auto px-6 py-8 h-[calc(100vh-4rem)] flex flex-col space-y-4 animate-fade-in">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-4 border-b border-[#292d30] gap-4 shrink-0">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <span className="w-1.5 h-1.5 rounded-full bg-[#9281f7]"></span>
            <span className="text-xs font-mono text-[#a1a4a5] uppercase tracking-wider">Интеллектуальный ассистент</span>
          </div>
          <h1 className="font-editorial text-2xl md:text-3xl text-white font-normal tracking-tight">
            AI-ассистент <span className="italic font-light text-[#f0f0f0]">кредитного риска</span>
          </h1>
        </div>

        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2 px-3 py-1.5 rounded-[6px] border border-[#292d30] text-xs font-mono bg-[#000000]">
            <span className="text-[#6e727a]">Движок:</span>
            {status?.ollama?.is_online ? (
              <div className="flex items-center gap-1.5">
                <span className="w-1.5 h-1.5 rounded-full bg-[#3ad389] animate-pulse"></span>
                {availableChatModels.length > 1 ? (
                  <select
                    value={chatModel}
                    onChange={(e) => setChatModel(e.target.value)}
                    className="bg-transparent text-white font-mono focus:outline-none cursor-pointer"
                  >
                    {availableChatModels.map(m => (
                      <option key={m} value={m} className="bg-[#000000] text-white">
                        {m}
                      </option>
                    ))}
                  </select>
                ) : (
                  <span className="text-white font-mono">
                    {chatModel}
                  </span>
                )}
              </div>
            ) : (
              <span className="text-[#ffca16] font-mono flex items-center gap-1.5">
                <span className="w-1.5 h-1.5 rounded-full bg-[#ffca16]"></span>
                VEYRA Expert Engine
              </span>
            )}
          </div>

          <button
            onClick={handleClearChat}
            className="btn-ghost p-2 text-[#6e727a] hover:text-white"
            title="Очистить историю диалога"
          >
            <Trash2 className="w-4 h-4" />
          </button>
        </div>
      </div>

      {activeContext && (
        <div className="p-4 rounded-[12px] border border-[#292d30] bg-[#000000] flex flex-col sm:flex-row sm:items-center justify-between gap-3 shrink-0 animate-fade-in">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-[6px] border border-[#292d30] flex items-center justify-center text-white shrink-0">
              <FileText className="w-4 h-4 text-[#9281f7]" />
            </div>
            <div>
              <div className="text-xs font-sans font-medium text-white flex items-center gap-2">
                <span>Контекст заёмщика: {activeContext.borrower_name}</span>
                <span className="font-mono text-[10px] text-[#9281f7]">[{activeContext.application_id}]</span>
              </div>
              <div className="text-[11px] font-mono text-[#a1a4a5] flex flex-wrap items-center gap-3 mt-0.5">
                <span>PD: <strong className="text-white">{activeContext.default_percentage}%</strong></span>
                <span>&bull;</span>
                <span>Риск: <strong className="text-[#ffca16]">{activeContext.risk_category}</strong></span>
                <span>&bull;</span>
                <span>Модель: <strong className="text-white">{activeContext.model_used}</strong></span>
              </div>
            </div>
          </div>

          <button
            onClick={onClearContext}
            className="text-xs font-mono text-[#6e727a] hover:text-white px-2.5 py-1 rounded-[4px] border border-[#292d30] hover:border-[#6e727a] transition-colors self-start sm:self-auto"
          >
            Сбросить контекст
          </button>
        </div>
      )}

      <div className="flex-1 rounded-[16px] border border-[#292d30] bg-[#000000] overflow-y-auto p-6 space-y-6">
        {messages.map((msg) => {
          const isUser = msg.role === 'user';
          return (
            <div
              key={msg.id}
              className={`flex flex-col ${isUser ? 'items-end' : 'items-start'} animate-fade-in`}
            >
              <div className="flex items-center gap-2 mb-1.5 px-1">
                <span className="text-[11px] font-mono text-[#6e727a]">
                  {isUser ? 'Вы' : (msg.model || 'VEYRA AI')}
                </span>
                <span className="text-[10px] text-[#6e727a] font-mono">&bull; {msg.timestamp}</span>
              </div>

              <div
                className={`max-w-[85%] rounded-[12px] px-5 py-4 text-xs leading-relaxed ${
                  isUser
                    ? 'border border-[#404448] bg-[#141618] text-white'
                    : 'border border-[#292d30] bg-[#08090a] text-[#f0f0f0]'
                }`}
              >
                <div className="whitespace-pre-wrap space-y-2 font-sans">
                  {msg.content}
                </div>

                {msg.rag_sources && msg.rag_sources.length > 0 && (
                  <div className="mt-3 pt-2.5 border-t border-[#292d30] flex items-center gap-2 text-[10px] text-[#9281f7] font-mono">
                    <BookOpen className="w-3.5 h-3.5 shrink-0" />
                    <span>Источник RAG: {msg.rag_sources.join(', ')}</span>
                  </div>
                )}
              </div>
            </div>
          );
        })}

        {isGenerating && (
          <div className="flex items-center gap-2 text-xs text-[#a1a4a5] font-mono p-2">
            <div className="w-3.5 h-3.5 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
            <span>Генерация ответа и анализ факторов...</span>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      <div className="flex items-center gap-2 overflow-x-auto pb-1 shrink-0">
        <span className="text-[11px] text-[#6e727a] font-mono shrink-0 flex items-center gap-1.5">
          <Sparkles className="w-3 h-3 text-[#9281f7]" />
          Быстрый запрос:
        </span>
        {quickPrompts.map((prompt, idx) => (
          <button
            key={idx}
            onClick={() => sendMessage(prompt)}
            disabled={isGenerating}
            className="announcement-pill text-[11px] font-mono cursor-pointer shrink-0"
          >
            <span>{prompt}</span>
          </button>
        ))}
      </div>

      <form
        onSubmit={(e) => { e.preventDefault(); sendMessage(); }}
        className="flex items-center gap-3 shrink-0"
      >
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Задайте вопрос по кредитному риску, SHAP или моделям ML..."
          disabled={isGenerating}
          className="flex-1 bg-[#000000] border border-[#292d30] rounded-[6px] px-4 py-3 text-xs text-white placeholder-[#6e727a] focus:outline-none focus:border-white transition-colors"
        />

        <button
          type="submit"
          disabled={!input.trim() || isGenerating}
          className="btn-solid-white py-3 px-5 text-xs"
        >
          <span>Отправить</span>
          <Send className="w-3.5 h-3.5" />
        </button>
      </form>
    </div>
  );
};
