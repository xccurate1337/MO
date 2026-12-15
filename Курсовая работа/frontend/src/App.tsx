import React, { useState, useEffect, useRef } from 'react';
import { Navbar } from './components/Navbar';
import { OknoPodrobnosteiOtsenki } from './components/OknoPodrobnosteiOtsenki';
import { GlavnayaStranitsa } from './pages/GlavnayaStranitsa';
import { StranitsaOtsenki } from './pages/StranitsaOtsenki';
import { AnalitikaModeley } from './pages/AnalitikaModeley';
import { StranitsaPomoshnika } from './pages/StranitsaPomoshnika';
import { IstoriyaOtsenok } from './pages/IstoriyaOtsenok';
import { BazaZnaniy } from './pages/BazaZnaniy';
import { NastroikiSistemy } from './pages/NastroikiSistemy';
import { api } from './services/zaprosy_k_serveru';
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
    zagruzitNachalnyeDannye();
    // Периодическая проверка состояния сервера каждые 10 секунд
    const timer = setInterval(proveritStatusServera, 10000);
    return () => clearInterval(timer);
  }, []);

  // Загрузка статуса сервера и статистики для главной страницы
  const zagruzitNachalnyeDannye = async () => {
    setIsStatsLoading(true);
    await Promise.all([
      proveritStatusServera(),
      zagruzitStatistikuGlavnoi()
    ]);
    setIsStatsLoading(false);
  };

  // Проверка, отвечает ли сервер и база данных
  const proveritStatusServera = async () => {
    try {
      const data = await api.getSystemStatus();
      setStatus(data);
      setBackendOffline(false);
      setBackendError(null);
      if (wasOfflineRef.current) {
        wasOfflineRef.current = false;
        zagruzitStatistikuGlavnoi();
      }
    } catch (e: any) {
      console.error('Failed to fetch system status:', e);
      wasOfflineRef.current = true;
      setBackendOffline(true);
      setBackendError(e?.message || 'Backend сервер недоступен (порт 8000 не отвечает).');
      setStatus(null);
    }
  };

  // Загрузка общей статистики по оценённым клиентам
  const zagruzitStatistikuGlavnoi = async () => {
    try {
      setStatsError(null);
      const data = await api.getDashboardStats();
      setDashboardStats(data);
    } catch (e: any) {
      console.error('Failed to fetch dashboard stats:', e);
      setStatsError(e?.message || 'Не удалось загрузить статистику с сервера.');
    }
  };

  // Переход в чат с ИИ для разбора выбранной заявки
  const otkrytRazborVChate = (item: EvaluationItem) => {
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
              onClick={zagruzitNachalnyeDannye}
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
          <GlavnayaStranitsa
            stats={dashboardStats}
            isLoading={isStatsLoading}
            error={statsError}
            onRetry={zagruzitNachalnyeDannye}
            onOpenReport={(item) => setActiveModalItem(item)}
            onNavigateToScoring={() => setCurrentTab('scoring')}
            onNavigateToAnalytics={() => setCurrentTab('analytics')}
          />
        )}

        {currentTab === 'scoring' && (
          <StranitsaOtsenki
            onExplainWithAI={otkrytRazborVChate}
            onEvaluationSuccess={zagruzitStatistikuGlavnoi}
          />
        )}

        {currentTab === 'analytics' && (
          <AnalitikaModeley />
        )}

        {currentTab === 'assistant' && (
          <StranitsaPomoshnika
            activeContext={aiContextItem}
            onClearContext={() => setAiContextItem(null)}
            status={status}
          />
        )}

        {currentTab === 'history' && (
          <IstoriyaOtsenok
            onOpenReport={(item) => setActiveModalItem(item)}
          />
        )}

        {currentTab === 'knowledge' && (
          <BazaZnaniy />
        )}

        {currentTab === 'settings' && (
          <NastroikiSistemy
            status={status}
            onRefreshStatus={proveritStatusServera}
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

      <OknoPodrobnosteiOtsenki
        item={activeModalItem}
        onClose={() => setActiveModalItem(null)}
        onExplainWithAI={otkrytRazborVChate}
      />
    </div>
  );
};

export default App;
