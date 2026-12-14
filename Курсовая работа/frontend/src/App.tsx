import React, { useState, useEffect, useRef } from 'react';
import { Navbar } from './components/Navbar';
import { EvaluationModal } from './components/EvaluationModal';
import { DashboardPage } from './pages/DashboardPage';
import { ScoringPage } from './pages/ScoringPage';
import { AnalyticsPage } from './pages/AnalyticsPage';
import { AssistantPage } from './pages/AssistantPage';
import { HistoryPage } from './pages/HistoryPage';
import { KnowledgeBasePage } from './pages/KnowledgeBasePage';
import { SettingsPage } from './pages/SettingsPage';
import { api } from './services/api';
import { SystemStatus, DashboardStats, EvaluationItem } from './types';
import { AlertTriangle, RefreshCw } from 'lucide-react';

export const App: React.FC = () => {
  const [currentTab, setCurrentTab] = useState<string>('dashboard');
  const [status, setStatus] = useState<SystemStatus | null>(null);
  const [dashboardStats, setDashboardStats] = useState<DashboardStats | null>(null);
  const [isStatsLoading, setIsStatsLoading] = useState<boolean>(true);
  const [statsError, setStatsError] = useState<string | null>(null);
  const [backendOffline, setBackendOffline] = useState<boolean>(false);
  const [backendError, setBackendError] = useState<string | null>(null);
  const wasOfflineRef = useRef<boolean>(false);

  const [activeModalItem, setActiveModalItem] = useState<EvaluationItem | null>(null);
  const [aiContextItem, setAiContextItem] = useState<EvaluationItem | null>(null);

  useEffect(() => {
    loadInitialData();
    // Периодическая проверка состояния сервера
    const timer = setInterval(fetchSystemStatus, 10000);
    return () => clearInterval(timer);
  }, []);

  const loadInitialData = async () => {
    setIsStatsLoading(true);
    await Promise.all([
      fetchSystemStatus(),
      fetchDashboardStats()
    ]);
    setIsStatsLoading(false);
  };

  const fetchSystemStatus = async () => {
    try {
      const data = await api.getSystemStatus();
      setStatus(data);
      setBackendOffline(false);
      setBackendError(null);
      if (wasOfflineRef.current) {
        wasOfflineRef.current = false;
        fetchDashboardStats();
      }
    } catch (e: any) {
      console.error('Failed to fetch system status:', e);
      wasOfflineRef.current = true;
      setBackendOffline(true);
      setBackendError(e?.message || 'Backend сервер недоступен (порт 8000 не отвечает).');
      setStatus(null);
    }
  };

  const fetchDashboardStats = async () => {
    try {
      setStatsError(null);
      const data = await api.getDashboardStats();
      setDashboardStats(data);
    } catch (e: any) {
      console.error('Failed to fetch dashboard stats:', e);
      setStatsError(e?.message || 'Не удалось загрузить статистику с сервера.');
    }
  };

  const handleExplainWithAI = (item: EvaluationItem) => {
    setAiContextItem(item);
    setCurrentTab('assistant');
  };

  return (
    <div className="min-h-screen bg-[#000000] text-[#f0f0f0] selection:bg-[#9281f7]/30 selection:text-white flex flex-col">
      <Navbar
        currentTab={currentTab}
        setCurrentTab={setCurrentTab}
        status={status}
        onQuickScore={() => setCurrentTab('scoring')}
      />

      {(backendOffline || status?.database?.is_online === false) && (
        <div className="bg-[#ff6465]/10 border-b border-[#ff6465]/30 px-6 py-2.5">
          <div className="max-w-[1360px] mx-auto flex flex-col sm:flex-row items-start sm:items-center justify-between gap-2 text-xs font-mono">
            <div className="flex items-center gap-2.5 text-[#ff9592]">
              <AlertTriangle className="w-4 h-4 shrink-0" />
              <span>
                {backendOffline
                  ? (backendError || 'Backend сервер недоступен. Интерфейс работает в автономном режиме; API-функции временно недоступны.')
                  : `Backend работает, но база данных SQLite недоступна: ${status?.database?.error || 'ошибка подключения'}`}
              </span>
            </div>
            <button
              onClick={loadInitialData}
              className="inline-flex items-center gap-1.5 px-3 py-1 rounded-[6px] border border-[#ff6465]/40 text-[#ff9592] hover:bg-[#ff6465]/15 transition-colors shrink-0 cursor-pointer"
            >
              <RefreshCw className="w-3 h-3" />
              <span>Проверить соединение</span>
            </button>
          </div>
        </div>
      )}

      <main className="flex-1 w-full">
        {currentTab === 'dashboard' && (
          <DashboardPage
            stats={dashboardStats}
            isLoading={isStatsLoading}
            error={statsError}
            onRetry={loadInitialData}
            onOpenReport={(item) => setActiveModalItem(item)}
            onNavigateToScoring={() => setCurrentTab('scoring')}
            onNavigateToAnalytics={() => setCurrentTab('analytics')}
          />
        )}

        {currentTab === 'scoring' && (
          <ScoringPage
            onExplainWithAI={handleExplainWithAI}
            onEvaluationSuccess={fetchDashboardStats}
          />
        )}

        {currentTab === 'analytics' && (
          <AnalyticsPage />
        )}

        {currentTab === 'assistant' && (
          <AssistantPage
            activeContext={aiContextItem}
            onClearContext={() => setAiContextItem(null)}
            status={status}
          />
        )}

        {currentTab === 'history' && (
          <HistoryPage
            onOpenReport={(item) => setActiveModalItem(item)}
          />
        )}

        {currentTab === 'knowledge' && (
          <KnowledgeBasePage />
        )}

        {currentTab === 'settings' && (
          <SettingsPage
            status={status}
            onRefreshStatus={fetchSystemStatus}
          />
        )}
      </main>

      <footer className="border-t border-[#292d30] py-8 px-6 bg-[#000000]">
        <div className="max-w-[1360px] mx-auto flex flex-col md:flex-row items-center justify-between gap-4 text-[12px] font-mono text-[#6e727a]">
          <div className="flex items-center gap-3">
            <span className="text-white font-medium">VEYRA</span>
            <span>&mdash;</span>
            <span>Система оценки кредитного риска</span>
          </div>
          <div className="flex items-center gap-6">
            <span>UCI Default of Credit Card Clients (30k)</span>
            <span>CatBoost &bull; Random Forest &bull; Logistic Regression</span>
            <span>SHAP &bull; Ollama</span>
          </div>
        </div>
      </footer>

      <EvaluationModal
        item={activeModalItem}
        onClose={() => setActiveModalItem(null)}
        onExplainWithAI={handleExplainWithAI}
      />
    </div>
  );
};

export default App;
