import {
  DashboardStats,
  ScoringResult,
  EvaluationItem,
  ModelAnalytics,
  RAGDocument,
  SystemStatus
} from '../types';

const API_BASE = '/api';

export type ApiErrorCode = 'BACKEND_UNAVAILABLE' | 'DB_UNAVAILABLE' | 'TIMEOUT' | 'API_ERROR';

export class ApiError extends Error {
  code: ApiErrorCode;
  status?: number;

  constructor(message: string, code: ApiErrorCode = 'API_ERROR', status?: number) {
    super(message);
    this.name = 'ApiError';
    this.code = code;
    this.status = status;
  }
}

// Общая функция для отправки запросов на сервер и обработки ошибок
async function zaprositJson<T>(
  path: string,
  options: RequestInit = {},
  fallbackMessage = 'Ошибка обращения к серверу',
  timeoutMs = 10000
): Promise<T> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);

  try {
    const res = await fetch(`${API_BASE}${path}`, {
      ...options,
      signal: controller.signal
    });

    if (!res.ok) {
      const contentType = res.headers.get('content-type') || '';
      if (contentType.includes('application/json')) {
        const errBody = await res.json().catch(() => null);
        if (errBody?.error_code === 'DB_UNAVAILABLE') {
          throw new ApiError(
            errBody.detail || 'База данных недоступна',
            'DB_UNAVAILABLE',
            res.status
          );
        }
        throw new ApiError(
          errBody?.detail || fallbackMessage,
          res.status >= 502 ? 'BACKEND_UNAVAILABLE' : 'API_ERROR',
          res.status
        );
      }

      // Прокси Vite возвращает 500/502/504 без JSON, если backend на порту 8000 не отвечает
      if (res.status === 500 || res.status === 502 || res.status === 503 || res.status === 504) {
        throw new ApiError(
          'Backend сервер недоступен (порт 8000 не отвечает). Запустите start_backend.bat.',
          'BACKEND_UNAVAILABLE',
          res.status
        );
      }

      throw new ApiError(fallbackMessage, 'API_ERROR', res.status);
    }

    return (await res.json()) as T;
  } catch (err: any) {
    if (err instanceof ApiError) {
      throw err;
    }
    if (err?.name === 'AbortError') {
      throw new ApiError(
        'Тайм-аут ожидания ответа от сервера (Backend).',
        'TIMEOUT'
      );
    }
    throw new ApiError(
      'Нет соединения с Backend сервером. Проверьте, запущен ли start_backend.bat.',
      'BACKEND_UNAVAILABLE'
    );
  } finally {
    clearTimeout(timer);
  }
}

export const api = {
  async getSystemStatus(): Promise<SystemStatus> {
    return zaprositJson<SystemStatus>('/system/status', {}, 'Ошибка получения статуса системы', 5000);
  },

  async getDashboardStats(): Promise<DashboardStats> {
    return zaprositJson<DashboardStats>('/dashboard/stats', {}, 'Ошибка загрузки статистики дашборда');
  },

  async predictSingle(data: Record<string, any>): Promise<ScoringResult> {
    return zaprositJson<ScoringResult>(
      '/scoring/predict',
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data)
      },
      'Ошибка выполнения оценки заёмщика',
      15000
    );
  },

  async predictBatch(file: File, modelName?: string): Promise<any> {
    const formData = new FormData();
    formData.append('file', file);
    if (modelName) formData.append('model_name', modelName);

    return zaprositJson<any>(
      '/scoring/batch',
      {
        method: 'POST',
        body: formData
      },
      'Ошибка массовой оценки',
      60000
    );
  },

  getBatchDownloadUrl(batchId: string): string {
    return `${API_BASE}/scoring/download-batch/${batchId}`;
  },

  getTemplateDownloadUrl(): string {
    return `${API_BASE}/scoring/template`;
  },

  async getModelAnalytics(): Promise<ModelAnalytics> {
    return zaprositJson<ModelAnalytics>('/models/analytics', {}, 'Ошибка загрузки аналитики моделей');
  },

  async getHistory(params?: { search?: string; risk?: string; limit?: number; offset?: number }): Promise<{
    total: number;
    items: EvaluationItem[];
  }> {
    const query = new URLSearchParams();
    if (params?.search) query.append('search', params.search);
    if (params?.risk) query.append('risk', params.risk);
    if (params?.limit) query.append('limit', params.limit.toString());
    if (params?.offset) query.append('offset', params.offset.toString());

    return zaprositJson<{ total: number; items: EvaluationItem[] }>(
      `/history?${query.toString()}`,
      {},
      'Ошибка загрузки истории оценок'
    );
  },

  async getEvaluationDetail(id: number): Promise<EvaluationItem> {
    return zaprositJson<EvaluationItem>(`/history/${id}`, {}, 'Ошибка загрузки отчёта оценки');
  },

  getHistoryExportUrl(): string {
    return `${API_BASE}/history/export/csv`;
  },

  async getRAGDocuments(): Promise<RAGDocument[]> {
    return zaprositJson<RAGDocument[]>('/rag/documents', {}, 'Ошибка загрузки документов базы знаний');
  },

  async uploadRAGDocument(file: File): Promise<RAGDocument> {
    const formData = new FormData();
    formData.append('file', file);
    return zaprositJson<RAGDocument>(
      '/rag/upload',
      {
        method: 'POST',
        body: formData
      },
      'Ошибка загрузки документа',
      30000
    );
  },

  async deleteRAGDocument(id: number): Promise<void> {
    await zaprositJson<any>(
      `/rag/documents/${id}`,
      { method: 'DELETE' },
      'Ошибка удаления документа'
    );
  },

  async testRAGQuery(query: string): Promise<any> {
    return zaprositJson<any>(
      '/rag/query',
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query, top_k: 3 })
      },
      'Ошибка тестирования поиска'
    );
  },

  async sendChatMessage(messages: { role: string; content: string }[], mlContext?: any, modelName?: string): Promise<any> {
    return zaprositJson<any>(
      '/ai/chat',
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ messages, ml_context: mlContext, model_name: modelName })
      },
      'Ошибка генерации ответа ассистента',
      60000
    );
  },

  async getSettings(): Promise<Record<string, string>> {
    return zaprositJson<Record<string, string>>('/settings', {}, 'Ошибка загрузки настроек');
  },

  async updateSettings(data: Record<string, string>): Promise<void> {
    await zaprositJson<any>(
      '/settings',
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data)
      },
      'Ошибка сохранения настроек'
    );
  }
};
