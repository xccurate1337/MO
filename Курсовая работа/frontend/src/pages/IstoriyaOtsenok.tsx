import React, { useState, useEffect } from 'react';
import { Search, Filter, Download, ArrowUpDown, ArrowUpRight } from 'lucide-react';
import { api } from '../services/zaprosy_k_serveru';
import { EvaluationItem } from '../types';

interface IstoriyaOtsenokProps {
  onOpenReport: (item: EvaluationItem) => void;
}

export const IstoriyaOtsenok: React.FC<IstoriyaOtsenokProps> = ({ onOpenReport }) => {
  const [items, setItems] = useState<EvaluationItem[]>([]);
  const [total, setTotal] = useState(0);
  const [search, setSearch] = useState('');
  const [riskFilter, setRiskFilter] = useState('Все');
  const [sortBy, setSortBy] = useState<'date' | 'probability'>('date');
  const [sortOrder, setSortOrder] = useState<'desc' | 'asc'>('desc');
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    loadHistory();
  }, [search, riskFilter]);

  const loadHistory = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const res = await api.getHistory({
        search: search.trim() || undefined,
        risk: riskFilter !== 'Все' ? riskFilter : undefined,
        limit: 100
      });
      setItems(res.items);
      setTotal(res.total);
    } catch (e: any) {
      console.error(e);
      setError(e?.message || 'Не удалось загрузить историю оценок.');
    } finally {
      setIsLoading(false);
    }
  };

  const sortedItems = [...items].sort((a, b) => {
    if (sortBy === 'probability') {
      return sortOrder === 'desc'
        ? b.default_probability - a.default_probability
        : a.default_probability - b.default_probability;
    }
    return sortOrder === 'desc'
      ? new Date(b.created_at).getTime() - new Date(a.created_at).getTime()
      : new Date(a.created_at).getTime() - new Date(b.created_at).getTime();
  });

  const toggleSort = (type: 'date' | 'probability') => {
    if (sortBy === type) {
      setSortOrder(prev => prev === 'desc' ? 'asc' : 'desc');
    } else {
      setSortBy(type);
      setSortOrder('desc');
    }
  };

  const getRiskStatusDot = (category: string) => {
    switch (category) {
      case 'Низкий':
        return '#3ad389';
      case 'Средний':
        return '#ffca16';
      case 'Высокий':
      default:
        return '#ff9592';
    }
  };

  return (
    <div className="max-w-[1360px] mx-auto px-6 py-10 space-y-8 animate-fade-in">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between pb-6 border-b border-[#292d30] gap-4">
        <div>
          <div className="flex items-center gap-2 mb-2">
            <span className="w-1.5 h-1.5 rounded-full bg-[#9281f7]"></span>
            <span className="text-xs font-mono text-[#a1a4a5] uppercase tracking-wider">Журнал проверок</span>
          </div>
          <h1 className="font-editorial text-3xl md:text-4xl text-white font-normal tracking-tight">
            История скоринговых <span className="italic font-light text-[#f0f0f0]">расчётов</span>
          </h1>
          <p className="text-xs text-[#a1a4a5] mt-1 font-sans">
            Журнал проведённых скоринговых оценок и решений (всего записей: {total})
          </p>
        </div>

        <a
          href={api.getHistoryExportUrl()}
          download
          className="btn-ghost self-start sm:self-auto"
        >
          <Download className="w-3.5 h-3.5 text-[#9281f7]" />
          <span>Экспорт реестра в CSV</span>
        </a>
      </div>

      {error && (
        <div className="p-4 rounded-[8px] border border-[#ff6465]/40 bg-[#ff6465]/10 text-xs font-mono text-[#ff9592] flex items-center justify-between gap-3">
          <span>[Ошибка]: {error}</span>
          <button
            onClick={loadHistory}
            className="px-3 py-1 rounded-[6px] border border-[#ff6465]/40 hover:bg-[#ff6465]/15 transition-colors cursor-pointer shrink-0"
          >
            Повторить
          </button>
        </div>
      )}

      <div className="p-4 rounded-[16px] border border-[#292d30] bg-[#000000] flex flex-col md:flex-row items-stretch md:items-center justify-between gap-4">
        <div className="relative flex-1 max-w-md">
          <Search className="w-3.5 h-3.5 text-[#6e727a] absolute left-3.5 top-3" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Поиск по ID заявки или ФИО заёмщика..."
            className="w-full bg-[#000000] border border-[#292d30] rounded-[6px] pl-9 pr-4 py-2 text-xs text-white placeholder-[#6e727a] focus:outline-none focus:border-white transition-colors"
          />
        </div>

        <div className="flex items-center gap-2 overflow-x-auto">
          <span className="text-xs font-mono text-[#6e727a] flex items-center gap-1.5 shrink-0">
            <Filter className="w-3 h-3 text-[#9281f7]" />
            Категория:
          </span>
          {['Все', 'Низкий', 'Средний', 'Высокий'].map((cat) => (
            <button
              key={cat}
              onClick={() => setRiskFilter(cat)}
              className={`px-3 py-1.5 rounded-[6px] text-xs font-mono transition-colors border ${
                riskFilter === cat
                  ? 'bg-[#181a1c] border-white text-white'
                  : 'bg-[#000000] border-[#292d30] text-[#6e727a] hover:text-[#a1a4a5] hover:border-[#404448]'
              }`}
            >
              {cat}
            </button>
          ))}
        </div>
      </div>

      <div className="rounded-[16px] border border-[#292d30] bg-[#000000] overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-[#000000] text-[#6e727a] uppercase font-mono text-[10px] tracking-wider border-b border-[#292d30]">
              <tr>
                <th className="py-3 px-6 font-normal">ID заявки</th>
                <th
                  className="py-3 px-6 cursor-pointer hover:text-white transition-colors font-normal"
                  onClick={() => toggleSort('date')}
                >
                  <div className="flex items-center gap-1.5">
                    <span>Дата</span>
                    <ArrowUpDown className="w-3 h-3 text-[#6e727a]" />
                  </div>
                </th>
                <th className="py-3 px-6 font-normal">Заёмщик</th>
                <th className="py-3 px-6 font-normal">Кредитный лимит</th>
                <th className="py-3 px-6 font-normal">Возраст</th>
                <th
                  className="py-3 px-6 cursor-pointer hover:text-white transition-colors font-normal"
                  onClick={() => toggleSort('probability')}
                >
                  <div className="flex items-center gap-1.5">
                    <span>Вероятность дефолта (PD)</span>
                    <ArrowUpDown className="w-3 h-3 text-[#6e727a]" />
                  </div>
                </th>
                <th className="py-3 px-6 font-normal">Уровень риска</th>
                <th className="py-3 px-6 font-normal">Алгоритм</th>
                <th className="py-3 px-6 text-right font-normal">Отчёт</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#292d30] font-mono">
              {isLoading ? (
                <tr>
                  <td colSpan={9} className="py-12 text-center text-xs text-[#a1a4a5] font-mono">
                    <div className="inline-block w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin mr-2"></div>
                    Загрузка записей...
                  </td>
                </tr>
              ) : sortedItems.length === 0 ? (
                <tr>
                  <td colSpan={9} className="py-12 text-center text-xs text-[#6e727a] font-mono">
                    Записей не найдено
                  </td>
                </tr>
              ) : (
                sortedItems.map((item) => {
                  const dotColor = getRiskStatusDot(item.risk_category);

                  return (
                    <tr key={item.id} className="hover:bg-[#121416]/60 transition-colors">
                      <td className="py-3.5 px-6 font-medium text-white">
                        {item.application_id}
                      </td>
                      <td className="py-3.5 px-6 text-[#6e727a] text-[11px]">
                        {new Date(item.created_at).toLocaleString('ru-RU')}
                      </td>
                      <td className="py-3.5 px-6 font-sans font-medium text-[#f0f0f0]">
                        {item.borrower_name}
                      </td>
                      <td className="py-3.5 px-6 text-[#a1a4a5]">
                        {item.limit_bal.toLocaleString()} ₽
                      </td>
                      <td className="py-3.5 px-6 text-[#6e727a]">
                        {item.age} лет
                      </td>
                      <td className="py-3.5 px-6 font-bold text-white">
                        {item.default_percentage}%
                      </td>
                      <td className="py-3.5 px-6">
                        <span className="inline-flex items-center gap-1.5 text-[11px] text-[#f0f0f0]">
                          <span className="w-1.5 h-1.5 rounded-full" style={{ backgroundColor: dotColor }}></span>
                          <span>{item.risk_category}</span>
                        </span>
                      </td>
                      <td className="py-3.5 px-6 text-[#6e727a] text-[11px]">
                        {item.model_used}
                      </td>
                      <td className="py-3.5 px-6 text-right">
                        <button
                          onClick={() => onOpenReport(item)}
                          className="px-2.5 py-1 text-xs text-[#f0f0f0] hover:text-white border border-[#292d30] hover:border-white rounded-[4px] inline-flex items-center gap-1.5 transition-colors"
                        >
                          <span>Открыть</span>
                          <ArrowUpRight className="w-3 h-3 text-[#6e727a]" />
                        </button>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
