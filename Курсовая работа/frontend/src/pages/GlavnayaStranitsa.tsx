import React from 'react';
import { ArrowUpRight, ChevronRight } from 'lucide-react';
import {
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Tooltip,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  AreaChart,
  Area
} from 'recharts';
import { DashboardStats, EvaluationItem } from '../types';
import { TrehmernayaFigura } from '../components/TrehmernayaFigura';

interface GlavnayaStranitsaProps {
  stats: DashboardStats | null;
  isLoading: boolean;
  error?: string | null;
  onRetry?: () => void;
  onOpenReport: (item: EvaluationItem) => void;
  onNavigateToScoring: () => void;
  onNavigateToAnalytics: () => void;
}

const TOOLTIP_STYLE = {
  backgroundColor: '#000000',
  borderColor: '#292d30',
  borderRadius: '6px',
  fontSize: '12px',
  fontFamily: 'JetBrains Mono, monospace',
  color: '#ffffff'
};

export const GlavnayaStranitsa: React.FC<GlavnayaStranitsaProps> = ({
  stats,
  isLoading,
  error,
  onRetry,
  onOpenReport,
  onNavigateToScoring,
  onNavigateToAnalytics
}) => {
  if (isLoading) {
    return (
      <div className="min-h-[70vh] flex items-center justify-center bg-black">
        <div className="flex flex-col items-center gap-3">
          <div className="w-6 h-6 border border-[#292d30] border-t-white rounded-full animate-spin"></div>
          <span className="text-xs font-mono text-[#a1a4a5] tracking-wide">Загрузка кредитной аналитики...</span>
        </div>
      </div>
    );
  }

  if (!stats) {
    return (
      <div className="min-h-[70vh] flex items-center justify-center bg-black px-6">
        <div className="max-w-md w-full border border-[#292d30] rounded-[12px] bg-[#0a0a0a] p-8 text-center space-y-4">
          <div className="w-10 h-10 mx-auto rounded-full bg-[#ff6465]/10 border border-[#ff6465]/30 flex items-center justify-center text-[#ff9592] font-mono text-sm">
            !
          </div>
          <h2 className="font-editorial text-2xl text-white">Сервер аналитики недоступен</h2>
          <p className="text-xs font-mono text-[#a1a4a5] leading-relaxed">
            {error || 'Не удалось получить данные от Backend (порт 8000). Убедитесь, что запущен start_backend.bat.'}
          </p>
          <div className="pt-2 flex items-center justify-center gap-3">
            {onRetry && (
              <button
                onClick={onRetry}
                className="h-9 px-4 rounded-[6px] border border-[#292d30] hover:border-white text-xs font-mono text-white transition-colors cursor-pointer"
              >
                Повторить попытку
              </button>
            )}
            <button
              onClick={onNavigateToScoring}
              className="h-9 px-4 rounded-[6px] bg-white/5 hover:bg-white/10 text-xs font-mono text-[#a1a4a5] hover:text-white transition-colors cursor-pointer"
            >
              Перейти к форме оценки
            </button>
          </div>
        </div>
      </div>
    );
  }

  const approvalRatioData = [
    { name: 'Низкий риск (Одобрено)', count: stats.low_risk_count, fill: '#3ad389' },
    { name: 'Средний риск (Проверка)', count: stats.moderate_risk_count, fill: '#ffca16' },
    { name: 'Высокий риск (Отказ)', count: stats.high_risk_count, fill: '#ff6465' }
  ];

  return (
    <div className="min-h-screen bg-black text-[#f0f0f0] animate-fade-in pb-24">
      {/* Hero-секция */}
      <section className="relative border-b border-[#292d30] bg-[#000000]">
        <div className="max-w-[1360px] mx-auto px-6 pt-16 pb-20 lg:pt-20 lg:pb-24">
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-12 lg:gap-8 items-center">
            <div className="lg:col-span-7 space-y-8 z-10">
              <div>
                <button
                  onClick={onNavigateToAnalytics}
                  className="announcement-pill group cursor-pointer"
                >
                  <span className="w-1.5 h-1.5 rounded-full bg-[#9281f7]"></span>
                  <span className="text-[#a1a4a5] group-hover:text-white transition-colors">
                    CatBoost • SHAP TreeExplainer
                  </span>
                  <ChevronRight className="w-3.5 h-3.5 text-[#6e727a] group-hover:text-white transition-colors" />
                </button>
              </div>

              <h1 className="font-editorial text-5xl sm:text-6xl md:text-7xl lg:text-[76px] leading-[1.05] tracking-[-0.02em] text-white max-w-xl">
                Оценка<br />кредитного риска
              </h1>

              <p className="text-base sm:text-lg text-[#a1a4a5] font-sans leading-relaxed max-w-xl">
                Аналитическая система оценки платёжеспособности на базе градиентного бустинга. Расчёт вероятности дефолта заёмщика, декомпозиция факторов SHAP и встроенный AI-ассистент.
              </p>

              <div className="flex flex-wrap items-center gap-4 pt-2">
                <button
                  onClick={onNavigateToScoring}
                  className="btn-solid-white"
                >
                  <span>Начать оценку заёмщика</span>
                  <ArrowUpRight className="w-4 h-4" />
                </button>

                <button
                  onClick={onNavigateToAnalytics}
                  className="btn-ghost"
                >
                  <span>Сравнение моделей ML</span>
                </button>
              </div>

              <div className="pt-6 border-t border-[#292d30] grid grid-cols-4 gap-4 max-w-lg">
                <div>
                  <div className="font-mono text-lg font-medium text-white">30 000</div>
                  <div className="text-[11px] font-sans text-[#6e727a]">Заёмщиков UCI</div>
                </div>
                <div>
                  <div className="font-mono text-lg font-medium text-[#3ad389]">0.7782</div>
                  <div className="text-[11px] font-sans text-[#6e727a]">ROC-AUC CatBoost</div>
                </div>
                <div>
                  <div className="font-mono text-lg font-medium text-[#9281f7]">62.09%</div>
                  <div className="text-[11px] font-sans text-[#6e727a]">Recall дефолта</div>
                </div>
                <div>
                  <div className="font-mono text-lg font-medium text-white">&lt; 5 мс</div>
                  <div className="text-[11px] font-sans text-[#6e727a]">Инференс SHAP</div>
                </div>
              </div>
            </div>

            <div className="lg:col-span-5 flex items-center justify-center relative">
              <TrehmernayaFigura />
            </div>
          </div>
        </div>
      </section>

      {/* Аналитическая панель */}
      <section className="max-w-[1360px] mx-auto px-6 pt-16 space-y-12">
        <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4 border-b border-[#292d30] pb-6">
          <div>
            <div className="text-xs font-mono text-[#9281f7] uppercase tracking-wider mb-1.5 flex items-center gap-1.5">
              <span className="w-1.5 h-1.5 rounded-full bg-[#9281f7]"></span>
              Портфельная аналитика
            </div>
            <h2 className="text-2xl sm:text-3xl font-editorial text-white tracking-tight">
              Кредитная панель мониторинга
            </h2>
            <p className="text-xs sm:text-sm text-[#a1a4a5] mt-1">
              Агрегированные показатели риска, распределение вероятности невозврата и история скоринга
            </p>
          </div>

          <div className="flex items-center gap-3">
            <button
              onClick={onNavigateToScoring}
              className="btn-ghost text-xs py-2 px-3.5"
            >
              <span>+ Новая заявка</span>
            </button>
          </div>
        </div>

        {/* Сводка KPI */}
        <div className="grid grid-cols-2 md:grid-cols-5 border border-[#292d30] rounded-[16px] overflow-hidden bg-black divide-x divide-y md:divide-y-0 divide-[#292d30]">
          <div className="p-6">
            <span className="text-[11px] font-mono uppercase tracking-wider text-[#6e727a] block mb-2">
              Всего заявок
            </span>
            <div className="font-mono text-3xl font-medium text-white">
              {stats.total_count}
            </div>
            <div className="text-[11px] text-[#a1a4a5] mt-1.5 flex items-center gap-1.5">
              <span className="w-1.5 h-1.5 rounded-full bg-[#f0f0f0]"></span>
              <span>База скоринга</span>
            </div>
          </div>

          <div className="p-6">
            <span className="text-[11px] font-mono uppercase tracking-wider text-[#6e727a] block mb-2">
              Низкий риск
            </span>
            <div className="font-mono text-3xl font-medium text-[#3ad389]">
              {stats.low_risk_count}
            </div>
            <div className="text-[11px] text-[#a1a4a5] mt-1.5 flex items-center gap-1.5">
              <span className="w-1.5 h-1.5 rounded-full bg-[#3ad389]"></span>
              <span>{stats.low_risk_percent}% портфеля</span>
            </div>
          </div>

          <div className="p-6">
            <span className="text-[11px] font-mono uppercase tracking-wider text-[#6e727a] block mb-2">
              Средний риск
            </span>
            <div className="font-mono text-3xl font-medium text-[#ffca16]">
              {stats.moderate_risk_count}
            </div>
            <div className="text-[11px] text-[#a1a4a5] mt-1.5 flex items-center gap-1.5">
              <span className="w-1.5 h-1.5 rounded-full bg-[#ffca16]"></span>
              <span>{stats.moderate_risk_percent}% портфеля</span>
            </div>
          </div>

          <div className="p-6">
            <span className="text-[11px] font-mono uppercase tracking-wider text-[#6e727a] block mb-2">
              Высокий риск
            </span>
            <div className="font-mono text-3xl font-medium text-[#ff6465]">
              {stats.high_risk_count}
            </div>
            <div className="text-[11px] text-[#a1a4a5] mt-1.5 flex items-center gap-1.5">
              <span className="w-1.5 h-1.5 rounded-full bg-[#ff6465]"></span>
              <span>{stats.high_risk_percent}% портфеля</span>
            </div>
          </div>

          <div className="p-6 col-span-2 md:col-span-1">
            <span className="text-[11px] font-mono uppercase tracking-wider text-[#6e727a] block mb-2">
              Средний PD
            </span>
            <div className="font-mono text-3xl font-medium text-white">
              {stats.avg_percentage}%
            </div>
            <div className="text-[11px] text-[#a1a4a5] mt-1.5 flex items-center gap-1.5">
              <span className="w-1.5 h-1.5 rounded-full bg-[#9281f7]"></span>
              <span>Ожидаемый дефолт</span>
            </div>
          </div>
        </div>

        {/* Графики */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="p-6 rounded-[16px] border border-[#292d30] bg-black">
            <div className="flex items-center justify-between pb-4 border-b border-[#292d30] mb-4">
              <div>
                <h3 className="text-sm font-sans font-medium text-white">Распределение заёмщиков по категориям риска</h3>
                <p className="text-[11px] text-[#6e727a]">Зоны риска Базель II/III</p>
              </div>
              <span className="text-[11px] font-mono text-[#a1a4a5]">N = {stats.total_count}</span>
            </div>

            <div className="h-64 flex items-center">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={stats.risk_distribution}
                    cx="50%"
                    cy="50%"
                    innerRadius={70}
                    outerRadius={95}
                    paddingAngle={3}
                    dataKey="value"
                    stroke="#000000"
                    strokeWidth={2}
                  >
                    {stats.risk_distribution.map((_entry, index) => {
                      const color = index === 0 ? '#3ad389' : index === 1 ? '#ffca16' : '#ff6465';
                      return <Cell key={`cell-${index}`} fill={color} />;
                    })}
                  </Pie>
                  <Tooltip contentStyle={TOOLTIP_STYLE} />
                </PieChart>
              </ResponsiveContainer>

              <div className="w-48 space-y-3 pl-2 text-xs font-mono">
                {stats.risk_distribution.map((item, idx) => {
                  const color = idx === 0 ? '#3ad389' : idx === 1 ? '#ffca16' : '#ff6465';
                  return (
                    <div key={idx} className="flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <span className="w-2 h-2 rounded-full" style={{ backgroundColor: color }} />
                        <span className="text-[#a1a4a5] font-sans text-xs">{item.name}</span>
                      </div>
                      <span className="text-white font-medium">{item.value}</span>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>

          <div className="p-6 rounded-[16px] border border-[#292d30] bg-black">
            <div className="flex items-center justify-between pb-4 border-b border-[#292d30] mb-4">
              <div>
                <h3 className="text-sm font-sans font-medium text-white">Плотность распределения вероятности дефолта</h3>
                <p className="text-[11px] text-[#6e727a]">Гистограмма скоринговых оценок</p>
              </div>
              <span className="text-[11px] font-mono text-[#a1a4a5]">Шаг 10%</span>
            </div>

            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={stats.probability_histogram} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="2 2" stroke="#1c1f22" vertical={false} />
                  <XAxis dataKey="range" stroke="#6e727a" fontSize={11} tickLine={false} fontFamily="JetBrains Mono, monospace" />
                  <YAxis stroke="#6e727a" fontSize={11} tickLine={false} fontFamily="JetBrains Mono, monospace" />
                  <Tooltip contentStyle={TOOLTIP_STYLE} />
                  <Bar dataKey="count" fill="#f0f0f0" radius={[2, 2, 0, 0]} name="Заявки" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="p-6 rounded-[16px] border border-[#292d30] bg-black">
            <div className="flex items-center justify-between pb-4 border-b border-[#292d30] mb-4">
              <div>
                <h3 className="text-sm font-sans font-medium text-white">Динамика проведённых оценок</h3>
                <p className="text-[11px] text-[#6e727a]">Временной ряд поступления заявок</p>
              </div>
              <span className="text-[11px] font-mono text-[#a1a4a5]">7-дневный тренд</span>
            </div>

            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={stats.dynamics} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                  <defs>
                    <linearGradient id="dynamicsGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#ffffff" stopOpacity={0.25} />
                      <stop offset="95%" stopColor="#ffffff" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="2 2" stroke="#1c1f22" vertical={false} />
                  <XAxis dataKey="date" stroke="#6e727a" fontSize={11} tickLine={false} fontFamily="JetBrains Mono, monospace" />
                  <YAxis stroke="#6e727a" fontSize={11} tickLine={false} fontFamily="JetBrains Mono, monospace" />
                  <Tooltip contentStyle={TOOLTIP_STYLE} />
                  <Area type="monotone" dataKey="total" stroke="#ffffff" strokeWidth={1.5} fillOpacity={1} fill="url(#dynamicsGrad)" name="Всего оценок" />
                  <Area type="monotone" dataKey="high_risk" stroke="#ff6465" strokeWidth={1.5} fillOpacity={0} name="Высокий риск" />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="p-6 rounded-[16px] border border-[#292d30] bg-black">
            <div className="flex items-center justify-between pb-4 border-b border-[#292d30] mb-4">
              <div>
                <h3 className="text-sm font-sans font-medium text-white">Соотношение решений андеррайтинга</h3>
                <p className="text-[11px] text-[#6e727a]">Итог категоризации кредитного риска</p>
              </div>
              <span className="text-[11px] font-mono text-[#a1a4a5]">Статус</span>
            </div>

            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={approvalRatioData} layout="vertical" margin={{ top: 10, right: 20, left: 30, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="2 2" stroke="#1c1f22" horizontal={false} />
                  <XAxis type="number" stroke="#6e727a" fontSize={11} tickLine={false} fontFamily="JetBrains Mono, monospace" />
                  <YAxis type="category" dataKey="name" stroke="#a1a4a5" fontSize={11} tickLine={false} width={150} />
                  <Tooltip contentStyle={TOOLTIP_STYLE} />
                  <Bar dataKey="count" radius={[0, 3, 3, 0]} name="Количество">
                    {approvalRatioData.map((entry, index) => (
                      <Cell key={`bar-${index}`} fill={entry.fill} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>

        {/* Таблица последних оценок */}
        <div className="rounded-[16px] border border-[#292d30] overflow-hidden bg-black">
          <div className="p-6 border-b border-[#292d30] flex items-center justify-between">
            <div>
              <h3 className="text-base font-sans font-medium text-white">
                Последние оценки заёмщиков
              </h3>
              <p className="text-xs text-[#a1a4a5] mt-0.5">
                Реестр недавних прогнозов кредитного риска и решений модели
              </p>
            </div>
            <span className="text-xs font-mono text-[#6e727a]">
              8 последних записей
            </span>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-[#292d30] text-[#6e727a] uppercase font-mono text-[10px] tracking-wider bg-black">
                <tr>
                  <th className="py-3 px-6">ID заявки</th>
                  <th className="py-3 px-4">Дата</th>
                  <th className="py-3 px-4">Заёмщик</th>
                  <th className="py-3 px-4">Лимит кредита</th>
                  <th className="py-3 px-4">PD (Дефолт)</th>
                  <th className="py-3 px-4">Категория риска</th>
                  <th className="py-3 px-4">Модель</th>
                  <th className="py-3 px-6 text-right">Действие</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#1c1f22] font-sans">
                {stats.recent_evaluations.map((item) => {
                  const isLow = item.risk_category === 'Низкий';
                  const isMod = item.risk_category === 'Средний';
                  const dotColor = isLow ? '#3ad389' : isMod ? '#ffca16' : '#ff6465';

                  return (
                    <tr key={item.id} className="hover:bg-[#0a0c0e] transition-colors group">
                      <td className="py-3.5 px-6 font-mono font-medium text-white">
                        {item.application_id}
                      </td>
                      <td className="py-3.5 px-4 text-[#a1a4a5] font-mono text-[11px]">
                        {new Date(item.created_at).toLocaleDateString('ru-RU')}
                      </td>
                      <td className="py-3.5 px-4 text-[#f0f0f0] font-medium">
                        {item.borrower_name}
                      </td>
                      <td className="py-3.5 px-4 font-mono text-[#a1a4a5]">
                        {item.limit_bal.toLocaleString()} ₽
                      </td>
                      <td className="py-3.5 px-4 font-mono font-medium text-white">
                        {item.default_percentage}%
                      </td>
                      <td className="py-3.5 px-4">
                        <div className="inline-flex items-center gap-2">
                          <span className="w-2 h-2 rounded-full" style={{ backgroundColor: dotColor }} />
                          <span className="font-mono text-xs text-[#f0f0f0]">{item.risk_category}</span>
                        </div>
                      </td>
                      <td className="py-3.5 px-4 font-mono text-[11px] text-[#6e727a]">
                        {item.model_used}
                      </td>
                      <td className="py-3.5 px-6 text-right">
                        <button
                          onClick={() => onOpenReport(item)}
                          className="text-[#a1a4a5] hover:text-white transition-colors text-xs inline-flex items-center gap-1 font-mono group-hover:text-white"
                        >
                          <span>Отчёт</span>
                          <ArrowUpRight className="w-3.5 h-3.5 text-[#6e727a] group-hover:text-white" />
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      </section>
    </div>
  );
};
