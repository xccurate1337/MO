import React, { useState } from 'react';
import {
  UserCheck,
  UploadCloud,
  FileSpreadsheet,
  Download,
  Bot,
  ArrowUpRight,
  ArrowDownRight,
  CheckCircle2,
  HelpCircle,
  Sliders
} from 'lucide-react';
import { api } from '../services/zaprosy_k_serveru';
import { ScoringResult, EvaluationItem } from '../types';

interface StranitsaOtsenkiProps {
  onExplainWithAI: (item: EvaluationItem) => void;
  onEvaluationSuccess: () => void;
}

export const StranitsaOtsenki: React.FC<StranitsaOtsenkiProps> = ({ onExplainWithAI, onEvaluationSuccess }) => {
  const [mode, setMode] = useState<'manual' | 'batch'>('manual');
  const [selectedModel, setSelectedModel] = useState<string>('CatBoostClassifier');

  const [formData, setFormData] = useState<Record<string, any>>({
    borrower_name: 'Иванов Алексей Сергеевич',
    LIMIT_BAL: 120000,
    AGE: 32,
    SEX: 1,
    EDUCATION: 2,
    MARRIAGE: 1,
    PAY_0: 0,
    PAY_2: 0,
    PAY_3: 0,
    PAY_4: 0,
    PAY_5: 0,
    PAY_6: 0,
    BILL_AMT1: 28000,
    BILL_AMT2: 26500,
    BILL_AMT3: 25000,
    BILL_AMT4: 24000,
    BILL_AMT5: 22000,
    BILL_AMT6: 21000,
    PAY_AMT1: 3000,
    PAY_AMT2: 3000,
    PAY_AMT3: 2500,
    PAY_AMT4: 2500,
    PAY_AMT5: 2500,
    PAY_AMT6: 2500
  });

  const [isSubmitting, setIsSubmitting] = useState(false);
  const [result, setResult] = useState<ScoringResult | null>(null);

  const [csvFile, setCsvFile] = useState<File | null>(null);
  const [batchResult, setBatchResult] = useState<any | null>(null);
  const [isUploading, setIsUploading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const applyPreset = (type: 'low' | 'moderate' | 'high') => {
    if (type === 'low') {
      setFormData({
        borrower_name: 'Смирнова Екатерина Павловна',
        LIMIT_BAL: 250000,
        AGE: 38,
        SEX: 2,
        EDUCATION: 1,
        MARRIAGE: 1,
        PAY_0: -1, PAY_2: -1, PAY_3: -1, PAY_4: -1, PAY_5: -1, PAY_6: -1,
        BILL_AMT1: 15000, BILL_AMT2: 14000, BILL_AMT3: 12000, BILL_AMT4: 11000, BILL_AMT5: 9000, BILL_AMT6: 8000,
        PAY_AMT1: 15000, PAY_AMT2: 14000, PAY_AMT3: 12000, PAY_AMT4: 11000, PAY_AMT5: 9000, PAY_AMT6: 8000
      });
    } else if (type === 'moderate') {
      setFormData({
        borrower_name: 'Ковалёв Дмитрий Андреевич',
        LIMIT_BAL: 80000,
        AGE: 29,
        SEX: 1,
        EDUCATION: 2,
        MARRIAGE: 2,
        PAY_0: 1, PAY_2: 0, PAY_3: 0, PAY_4: 0, PAY_5: 0, PAY_6: 0,
        BILL_AMT1: 68000, BILL_AMT2: 65000, BILL_AMT3: 62000, BILL_AMT4: 58000, BILL_AMT5: 55000, BILL_AMT6: 52000,
        PAY_AMT1: 3000, PAY_AMT2: 3000, PAY_AMT3: 3000, PAY_AMT4: 3000, PAY_AMT5: 2500, PAY_AMT6: 2500
      });
    } else {
      setFormData({
        borrower_name: 'Михайлов Сергей Викторович',
        LIMIT_BAL: 40000,
        AGE: 24,
        SEX: 1,
        EDUCATION: 3,
        MARRIAGE: 2,
        PAY_0: 2, PAY_2: 2, PAY_3: 2, PAY_4: 1, PAY_5: 0, PAY_6: 0,
        BILL_AMT1: 39500, BILL_AMT2: 39000, BILL_AMT3: 38200, BILL_AMT4: 37500, BILL_AMT5: 36000, BILL_AMT6: 35000,
        PAY_AMT1: 500, PAY_AMT2: 500, PAY_AMT3: 500, PAY_AMT4: 1000, PAY_AMT5: 1000, PAY_AMT6: 1000
      });
    }
  };

  const handleInputChange = (field: string, value: any) => {
    setFormData(prev => ({ ...prev, [field]: value }));
  };

  const handleManualSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsSubmitting(true);
    setErrorMsg(null);
    try {
      const payload: Record<string, any> = {
        ...formData,
        model_name: selectedModel
      };

      const numericKeys = [
        'LIMIT_BAL', 'AGE', 'SEX', 'EDUCATION', 'MARRIAGE',
        'PAY_0', 'PAY_2', 'PAY_3', 'PAY_4', 'PAY_5', 'PAY_6',
        'BILL_AMT1', 'BILL_AMT2', 'BILL_AMT3', 'BILL_AMT4', 'BILL_AMT5', 'BILL_AMT6',
        'PAY_AMT1', 'PAY_AMT2', 'PAY_AMT3', 'PAY_AMT4', 'PAY_AMT5', 'PAY_AMT6'
      ];
      numericKeys.forEach(k => {
        const val = formData[k];
        payload[k] = val === '' ? 0 : Number(val);
      });

      const res = await api.predictSingle(payload);
      setResult(res);
      onEvaluationSuccess();
    } catch (err: any) {
      setErrorMsg(err.message || 'Ошибка выполнения оценки');
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleBatchFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      setCsvFile(e.target.files[0]);
      setBatchResult(null);
    }
  };

  const handleBatchSubmit = async () => {
    if (!csvFile) return;
    setIsUploading(true);
    setErrorMsg(null);
    try {
      const res = await api.predictBatch(csvFile, selectedModel);
      setBatchResult(res);
      onEvaluationSuccess();
    } catch (err: any) {
      setErrorMsg(err.message || 'Ошибка обработки CSV');
    } finally {
      setIsUploading(false);
    }
  };

  const handleSendToAI = () => {
    if (!result) return;
    const item: EvaluationItem = {
      id: result.id || 0,
      application_id: result.application_id,
      created_at: new Date().toISOString(),
      borrower_name: result.borrower_name,
      limit_bal: Number(formData.LIMIT_BAL) || 0,
      age: Number(formData.AGE) || 0,
      default_probability: result.default_probability,
      default_percentage: result.default_percentage,
      risk_category: result.risk_category,
      model_used: result.model_used,
      decision_notes: result.recommendation,
      shap_factors: result.shap_factors,
      input_data: formData
    };
    onExplainWithAI(item);
  };

  const getRiskStatusDot = (category: string) => {
    switch (category) {
      case 'Низкий':
        return { color: '#3ad389', label: 'Низкий риск (Одобрено)' };
      case 'Средний':
        return { color: '#ffca16', label: 'Умеренный риск (Ручная проверка)' };
      case 'Высокий':
      default:
        return { color: '#ff9592', label: 'Высокий риск (Отказ)' };
    }
  };

  return (
    <div className="max-w-[1360px] mx-auto px-6 py-10 space-y-8 animate-fade-in">
      <div className="flex flex-col md:flex-row md:items-end justify-between gap-6 pb-6 border-b border-[#292d30]">
        <div>
          <div className="flex items-center gap-2 mb-2">
            <span className="w-1.5 h-1.5 rounded-full bg-[#9281f7]"></span>
            <span className="text-xs font-mono text-[#a1a4a5] uppercase tracking-wider">Кредитный скоринг</span>
          </div>
          <h1 className="font-editorial text-3xl md:text-4xl text-white font-normal tracking-tight">
            Оценка <span className="italic font-light text-[#f0f0f0]">заёмщика</span>
          </h1>
          <p className="text-xs text-[#a1a4a5] mt-1 font-sans">
            Индивидуальный скоринг и пакетная обработка на основе CatBoost, Random Forest и SHAP
          </p>
        </div>

        <div className="flex items-center bg-[#000000] p-1 rounded-[6px] border border-[#292d30] self-start">
          <button
            onClick={() => setMode('manual')}
            className={`px-3.5 py-1.5 rounded-[4px] text-xs font-sans transition-all duration-150 ${
              mode === 'manual'
                ? 'bg-[#181a1c] text-white font-medium border border-[#292d30]'
                : 'text-[#6e727a] hover:text-[#a1a4a5]'
            }`}
          >
            Ручной ввод
          </button>
          <button
            onClick={() => setMode('batch')}
            className={`px-3.5 py-1.5 rounded-[4px] text-xs font-sans transition-all duration-150 ${
              mode === 'batch'
                ? 'bg-[#181a1c] text-white font-medium border border-[#292d30]'
                : 'text-[#6e727a] hover:text-[#a1a4a5]'
            }`}
          >
            Пакетная оценка (CSV)
          </button>
        </div>
      </div>

      <div className="p-4 rounded-[16px] border border-[#292d30] bg-[#000000] flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex items-center gap-2.5">
          <Sliders className="w-4 h-4 text-[#9281f7]" />
          <span className="text-xs font-mono text-[#a1a4a5] uppercase tracking-wider">Выбор алгоритма оценки:</span>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {[
            { id: 'CatBoostClassifier', label: 'CatBoostClassifier', badge: 'Основная (AUC 0.778)' },
            { id: 'Random Forest', label: 'Random Forest', badge: 'AUC 0.777' },
            { id: 'Logistic Regression', label: 'Logistic Regression', badge: 'Базовая' }
          ].map((m) => (
            <button
              key={m.id}
              onClick={() => setSelectedModel(m.id)}
              className={`px-3 py-1.5 rounded-[6px] text-xs font-mono transition-all duration-150 border ${
                selectedModel === m.id
                  ? 'border-white text-white bg-[#141618]'
                  : 'border-[#292d30] text-[#6e727a] hover:text-[#a1a4a5] hover:border-[#404448]'
              }`}
            >
              <span>{m.label}</span>
              <span className="ml-2 text-[10px] text-[#6e727a]">{m.badge}</span>
            </button>
          ))}
        </div>
      </div>

      {errorMsg && (
        <div className="p-4 rounded-[6px] bg-[#000000] border border-[#ff9592]/50 text-[#ff9592] text-xs font-mono">
          [Ошибка скоринга]: {errorMsg}
        </div>
      )}

      {/* Ручной ввод */}
      {mode === 'manual' && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
          <form onSubmit={handleManualSubmit} className="lg:col-span-7 space-y-6">
            <div className="p-4 rounded-[16px] border border-[#292d30] bg-[#000000] flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <span className="text-xs text-[#a1a4a5] flex items-center gap-2 font-mono">
                <HelpCircle className="w-3.5 h-3.5 text-[#9281f7]" />
                Готовые сценарии заёмщиков:
              </span>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => applyPreset('low')}
                  className="px-2.5 py-1 text-xs font-mono rounded-[6px] border border-[#292d30] hover:border-[#3ad389] text-[#a1a4a5] hover:text-[#3ad389] transition-colors flex items-center gap-1.5"
                >
                  <span className="w-1.5 h-1.5 rounded-full bg-[#3ad389]"></span>
                  <span>Надёжный</span>
                </button>
                <button
                  type="button"
                  onClick={() => applyPreset('moderate')}
                  className="px-2.5 py-1 text-xs font-mono rounded-[6px] border border-[#292d30] hover:border-[#ffca16] text-[#a1a4a5] hover:text-[#ffca16] transition-colors flex items-center gap-1.5"
                >
                  <span className="w-1.5 h-1.5 rounded-full bg-[#ffca16]"></span>
                  <span>Умеренный</span>
                </button>
                <button
                  type="button"
                  onClick={() => applyPreset('high')}
                  className="px-2.5 py-1 text-xs font-mono rounded-[6px] border border-[#292d30] hover:border-[#ff9592] text-[#a1a4a5] hover:text-[#ff9592] transition-colors flex items-center gap-1.5"
                >
                  <span className="w-1.5 h-1.5 rounded-full bg-[#ff9592]"></span>
                  <span>Проблемный</span>
                </button>
              </div>
            </div>

            <div className="p-6 rounded-[16px] border border-[#292d30] bg-[#000000] space-y-4">
              <div className="flex items-center justify-between pb-3 border-b border-[#292d30]">
                <h3 className="text-xs font-mono uppercase tracking-wider text-[#a1a4a5]">
                  1. Профиль заёмщика и условия кредита
                </h3>
                <span className="text-[10px] font-mono text-[#6e727a]">UCI Schema</span>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div className="sm:col-span-2">
                  <label className="text-xs text-[#a1a4a5] block mb-1.5">ФИО заёмщика</label>
                  <input
                    type="text"
                    value={formData.borrower_name}
                    onChange={(e) => handleInputChange('borrower_name', e.target.value)}
                    required
                    className="w-full bg-[#000000] border border-[#292d30] rounded-[6px] px-3.5 py-2 text-xs text-white focus:outline-none focus:border-white transition-colors"
                  />
                </div>

                <div>
                  <label className="text-xs text-[#a1a4a5] block mb-1.5 font-mono">Кредитный лимит (LIMIT_BAL, ₽)</label>
                  <input
                    type="number"
                    min="10000"
                    max="1000000"
                    step="5000"
                    value={formData.LIMIT_BAL}
                    onChange={(e) => handleInputChange('LIMIT_BAL', e.target.value)}
                    required
                    className="w-full bg-[#000000] border border-[#292d30] rounded-[6px] px-3.5 py-2 text-xs text-white font-mono focus:outline-none focus:border-white transition-colors"
                  />
                </div>

                <div>
                  <label className="text-xs text-[#a1a4a5] block mb-1.5 font-mono">Возраст (лет)</label>
                  <input
                    type="number"
                    min="18"
                    max="90"
                    value={formData.AGE}
                    onChange={(e) => handleInputChange('AGE', e.target.value)}
                    required
                    className="w-full bg-[#000000] border border-[#292d30] rounded-[6px] px-3.5 py-2 text-xs text-white font-mono focus:outline-none focus:border-white transition-colors"
                  />
                </div>

                <div>
                  <label className="text-xs text-[#a1a4a5] block mb-1.5">Пол</label>
                  <select
                    value={formData.SEX}
                    onChange={(e) => handleInputChange('SEX', Number(e.target.value))}
                    className="w-full bg-[#000000] border border-[#292d30] rounded-[6px] px-3.5 py-2 text-xs text-white focus:outline-none focus:border-white transition-colors"
                  >
                    <option value={1}>Мужской</option>
                    <option value={2}>Женский</option>
                  </select>
                </div>

                <div>
                  <label className="text-xs text-[#a1a4a5] block mb-1.5">Образование</label>
                  <select
                    value={formData.EDUCATION}
                    onChange={(e) => handleInputChange('EDUCATION', Number(e.target.value))}
                    className="w-full bg-[#000000] border border-[#292d30] rounded-[6px] px-3.5 py-2 text-xs text-white focus:outline-none focus:border-white transition-colors"
                  >
                    <option value={1}>Аспирантура / Магистратура</option>
                    <option value={2}>Высшее (Университет)</option>
                    <option value={3}>Среднее специальное</option>
                    <option value={4}>Другое</option>
                  </select>
                </div>

                <div className="sm:col-span-2">
                  <label className="text-xs text-[#a1a4a5] block mb-1.5">Семейное положение</label>
                  <select
                    value={formData.MARRIAGE}
                    onChange={(e) => handleInputChange('MARRIAGE', Number(e.target.value))}
                    className="w-full bg-[#000000] border border-[#292d30] rounded-[6px] px-3.5 py-2 text-xs text-white focus:outline-none focus:border-white transition-colors"
                  >
                    <option value={1}>Состоит в браке</option>
                    <option value={2}>Холост / Не замужем</option>
                    <option value={3}>Другое / Разведён(а)</option>
                  </select>
                </div>
              </div>
            </div>

            <div className="p-6 rounded-[16px] border border-[#292d30] bg-[#000000] space-y-4">
              <div className="flex items-center justify-between pb-3 border-b border-[#292d30]">
                <h3 className="text-xs font-mono uppercase tracking-wider text-[#a1a4a5]">
                  2. История платежей за 6 месяцев
                </h3>
                <span className="text-[10px] text-[#6e727a] font-mono">PAY_0 — PAY_6</span>
              </div>

              <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-2.5">
                {[
                  { key: 'PAY_0', label: '1м назад', detail: 'Сентябрь' },
                  { key: 'PAY_2', label: '2м назад', detail: 'Август' },
                  { key: 'PAY_3', label: '3м назад', detail: 'Июль' },
                  { key: 'PAY_4', label: '4м назад', detail: 'Июнь' },
                  { key: 'PAY_5', label: '5м назад', detail: 'Май' },
                  { key: 'PAY_6', label: '6м назад', detail: 'Апрель' }
                ].map((item) => (
                  <div key={item.key} className="space-y-1">
                    <label className="text-[10px] text-[#6e727a] block truncate font-mono" title={item.detail}>
                      {item.key} ({item.label})
                    </label>
                    <select
                      value={formData[item.key]}
                      onChange={(e) => handleInputChange(item.key, Number(e.target.value))}
                      className="w-full bg-[#000000] border border-[#292d30] rounded-[6px] px-2 py-1.5 text-xs text-white font-mono focus:outline-none focus:border-white transition-colors"
                    >
                      <option value={-1}>-1: вовремя</option>
                      <option value={0}>0: мин. платёж</option>
                      <option value={1}>1: задержка 1м</option>
                      <option value={2}>2: задержка 2м</option>
                      <option value={3}>3: задержка 3м</option>
                    </select>
                  </div>
                ))}
              </div>
            </div>

            <div className="p-6 rounded-[16px] border border-[#292d30] bg-[#000000] space-y-4">
              <div className="flex items-center justify-between pb-3 border-b border-[#292d30]">
                <h3 className="text-xs font-mono uppercase tracking-wider text-[#a1a4a5]">
                  3. Суммы счетов и фактических выплат (₽)
                </h3>
                <span className="text-[10px] text-[#6e727a] font-mono">BILL_AMT / PAY_AMT</span>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="text-xs text-[#a1a4a5] block mb-1.5 font-mono">Последний счёт (BILL_AMT1)</label>
                  <input
                    type="number"
                    value={formData.BILL_AMT1}
                    onChange={(e) => handleInputChange('BILL_AMT1', e.target.value)}
                    className="w-full bg-[#000000] border border-[#292d30] rounded-[6px] px-3.5 py-2 text-xs text-white font-mono focus:outline-none focus:border-white transition-colors"
                  />
                </div>
                <div>
                  <label className="text-xs text-[#a1a4a5] block mb-1.5 font-mono">Последний платёж (PAY_AMT1)</label>
                  <input
                    type="number"
                    value={formData.PAY_AMT1}
                    onChange={(e) => handleInputChange('PAY_AMT1', e.target.value)}
                    className="w-full bg-[#000000] border border-[#292d30] rounded-[6px] px-3.5 py-2 text-xs text-white font-mono focus:outline-none focus:border-white transition-colors"
                  />
                </div>
              </div>
            </div>

            <button
              type="submit"
              disabled={isSubmitting}
              className="w-full btn-solid-white py-3 justify-center text-sm font-medium"
            >
              <UserCheck className="w-4 h-4" />
              <span>{isSubmitting ? 'Выполняется скоринг...' : 'Рассчитать вероятность дефолта'}</span>
            </button>
          </form>

          <div className="lg:col-span-5 space-y-6">
            {result ? (
              <div className="p-6 rounded-[16px] border border-[#292d30] bg-[#000000] space-y-6 sticky top-24">
                <div className="flex items-center justify-between pb-4 border-b border-[#292d30]">
                  <div>
                    <span className="text-[11px] font-mono text-[#6e727a]">ID: {result.application_id}</span>
                    <h3 className="text-sm font-semibold text-white mt-0.5">{result.borrower_name}</h3>
                  </div>
                  <span className="text-[11px] font-mono text-[#a1a4a5] px-2 py-0.5 rounded-[4px] border border-[#292d30]">
                    {result.model_used}
                  </span>
                </div>

                <div className="p-6 rounded-[12px] border border-[#292d30] bg-[#000000] text-center space-y-2">
                  <span className="text-[11px] font-mono text-[#6e727a] uppercase tracking-wider block">
                    Вероятность дефолта (Probability of Default)
                  </span>
                  <div className="flex items-baseline justify-center gap-1">
                    <span className="text-6xl font-editorial font-bold text-white tracking-tight">
                      {result.default_percentage}
                    </span>
                    <span className="font-mono text-xl text-[#a1a4a5]">%</span>
                  </div>
                  <div className="pt-2">
                    {(() => {
                      const dot = getRiskStatusDot(result.risk_category);
                      return (
                        <span className="inline-flex items-center gap-2 px-3 py-1 rounded-full text-xs font-mono border border-[#292d30] text-white">
                          <span className="w-2 h-2 rounded-full" style={{ backgroundColor: dot.color }}></span>
                          <span>{dot.label}</span>
                        </span>
                      );
                    })()}
                  </div>
                </div>

                <div className="p-4 rounded-[8px] border border-[#292d30] bg-[#0e1011] text-xs text-[#f0f0f0] leading-relaxed">
                  <span className="text-[11px] font-mono text-[#9281f7] uppercase tracking-wider block mb-1.5">
                    Заключение кредитного комитета:
                  </span>
                  <p className="font-sans text-[#a1a4a5]">{result.recommendation}</p>
                </div>

                <div className="space-y-3">
                  <div className="flex items-center justify-between">
                    <h4 className="text-xs font-mono uppercase tracking-wider text-[#a1a4a5]">
                      Факторы риска (SHAP Values)
                    </h4>
                    <span className="text-[10px] font-mono text-[#6e727a]">&plusmn; Impact</span>
                  </div>

                  <div className="space-y-2">
                    {result.shap_factors.slice(0, 5).map((f, i) => (
                      <div key={i} className="p-2.5 rounded-[6px] border border-[#292d30] bg-[#000000] flex items-center justify-between text-xs">
                        <div className="flex items-center gap-2 truncate max-w-[70%]">
                          {f.impact > 0 ? (
                            <ArrowUpRight className="w-3.5 h-3.5 text-[#ff9592] shrink-0" />
                          ) : (
                            <ArrowDownRight className="w-3.5 h-3.5 text-[#3ad389] shrink-0" />
                          )}
                          <span className="text-[#a1a4a5] truncate" title={f.name}>{f.name}</span>
                        </div>
                        <span className={`font-mono font-medium ${f.impact > 0 ? 'text-[#ff9592]' : 'text-[#3ad389]'}`}>
                          {f.impact > 0 ? `+${f.impact.toFixed(3)}` : f.impact.toFixed(3)}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>

                <button
                  type="button"
                  onClick={handleSendToAI}
                  className="w-full btn-ghost py-2.5 justify-center text-xs"
                >
                  <Bot className="w-4 h-4 text-[#9281f7]" />
                  <span>Объяснить решение с AI-ассистентом</span>
                  <ArrowUpRight className="w-3.5 h-3.5 text-[#6e727a]" />
                </button>
              </div>
            ) : (
              <div className="p-8 rounded-[16px] border border-[#292d30] bg-[#000000] text-center flex flex-col items-center justify-center min-h-[420px]">
                <div className="w-12 h-12 rounded-[6px] border border-[#292d30] flex items-center justify-center mb-4 text-[#6e727a]">
                  <UserCheck className="w-6 h-6" />
                </div>
                <h4 className="text-sm font-medium text-white mb-1">Готов к скорингу</h4>
                <p className="text-xs text-[#a1a4a5] max-w-xs font-sans">
                  Заполните профиль заёмщика слева и запустите оценку. Результаты и декомпозиция SHAP отобразятся в этом окне.
                </p>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Пакетная оценка CSV */}
      {mode === 'batch' && (
        <div className="space-y-6">
          <div className="p-10 rounded-[16px] border border-dashed border-[#292d30] hover:border-[#6e727a] bg-[#000000] flex flex-col items-center justify-center text-center transition-colors">
            <div className="w-12 h-12 rounded-[6px] border border-[#292d30] flex items-center justify-center mb-4 text-[#a1a4a5]">
              <UploadCloud className="w-6 h-6 text-white" />
            </div>
            <h3 className="text-base font-semibold text-white mb-1">
              Пакетная загрузка реестра заёмщиков (CSV)
            </h3>
            <p className="text-xs text-[#a1a4a5] max-w-md mb-6 font-sans">
              Загрузите CSV-файл со структурой UCI Default of Credit Card Clients. Модель рассчитает скоринг для всех записей одновременно.
            </p>

            <div className="flex flex-wrap items-center justify-center gap-3">
              <label className="btn-solid-white cursor-pointer">
                <FileSpreadsheet className="w-3.5 h-3.5" />
                <span>{csvFile ? csvFile.name : 'Выбрать CSV-файл'}</span>
                <input type="file" accept=".csv" onChange={handleBatchFileChange} className="hidden" />
              </label>

              <a
                href={api.getTemplateDownloadUrl()}
                className="btn-ghost"
                download
              >
                <Download className="w-3.5 h-3.5 text-[#9281f7]" />
                <span>Скачать шаблон CSV</span>
              </a>

              {csvFile && (
                <button
                  onClick={handleBatchSubmit}
                  disabled={isUploading}
                  className="btn-ghost border-[#3ad389] text-[#3ad389] hover:bg-[#3ad389]/10"
                >
                  <CheckCircle2 className="w-3.5 h-3.5" />
                  <span>{isUploading ? 'Выполняется расчёт...' : 'Запустить скоринг реестра'}</span>
                </button>
              )}
            </div>
          </div>

          {batchResult && (
            <div className="rounded-[16px] border border-[#292d30] bg-[#000000] p-6 space-y-6 animate-fade-in">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-4 border-b border-[#292d30] gap-4">
                <div>
                  <h3 className="text-base font-semibold text-white">
                    Результаты пакета ({batchResult.summary.total_applicants} заёмщиков)
                  </h3>
                  <p className="text-xs font-mono text-[#a1a4a5] mt-0.5">
                    Средняя вероятность дефолта: {(batchResult.summary.avg_default_probability * 100).toFixed(1)}%
                  </p>
                </div>

                <a
                  href={api.getBatchDownloadUrl(batchResult.batch_id)}
                  download
                  className="btn-solid-white self-start"
                >
                  <Download className="w-3.5 h-3.5" />
                  <span>Экспортировать итоговый CSV</span>
                </a>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                <div className="p-4 rounded-[8px] border border-[#292d30] bg-[#000000]">
                  <div className="flex items-center gap-2 mb-1">
                    <span className="w-1.5 h-1.5 rounded-full bg-[#3ad389]"></span>
                    <span className="text-xs font-mono text-[#a1a4a5]">Низкий риск</span>
                  </div>
                  <div className="text-2xl font-mono font-bold text-white">
                    {batchResult.summary.low_risk_count}
                    <span className="text-xs font-normal text-[#6e727a] ml-2 font-mono">
                      ({batchResult.summary.low_risk_percent}%)
                    </span>
                  </div>
                </div>

                <div className="p-4 rounded-[8px] border border-[#292d30] bg-[#000000]">
                  <div className="flex items-center gap-2 mb-1">
                    <span className="w-1.5 h-1.5 rounded-full bg-[#ffca16]"></span>
                    <span className="text-xs font-mono text-[#a1a4a5]">Умеренный риск</span>
                  </div>
                  <div className="text-2xl font-mono font-bold text-white">
                    {batchResult.summary.moderate_risk_count}
                    <span className="text-xs font-normal text-[#6e727a] ml-2 font-mono">
                      ({batchResult.summary.moderate_risk_percent}%)
                    </span>
                  </div>
                </div>

                <div className="p-4 rounded-[8px] border border-[#292d30] bg-[#000000]">
                  <div className="flex items-center gap-2 mb-1">
                    <span className="w-1.5 h-1.5 rounded-full bg-[#ff9592]"></span>
                    <span className="text-xs font-mono text-[#a1a4a5]">Высокий риск</span>
                  </div>
                  <div className="text-2xl font-mono font-bold text-white">
                    {batchResult.summary.high_risk_count}
                    <span className="text-xs font-normal text-[#6e727a] ml-2 font-mono">
                      ({batchResult.summary.high_risk_percent}%)
                    </span>
                  </div>
                </div>
              </div>

              <div className="overflow-x-auto border border-[#292d30] rounded-[8px]">
                <table className="w-full text-left text-xs">
                  <thead className="bg-[#000000] text-[#6e727a] uppercase font-mono text-[10px] tracking-wider border-b border-[#292d30]">
                    <tr>
                      <th className="py-2.5 px-4 font-normal">#</th>
                      <th className="py-2.5 px-4 font-normal">ID заёмщика</th>
                      <th className="py-2.5 px-4 font-normal">Лимит</th>
                      <th className="py-2.5 px-4 font-normal">Возраст</th>
                      <th className="py-2.5 px-4 font-normal">PD</th>
                      <th className="py-2.5 px-4 font-normal">Категория</th>
                      <th className="py-2.5 px-4 font-normal">Рекомендация</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#292d30]">
                    {batchResult.preview.map((row: any) => {
                      const isLow = row.risk_category === 'Низкий';
                      const isMod = row.risk_category === 'Средний';
                      const dotColor = isLow ? '#3ad389' : isMod ? '#ffca16' : '#ff9592';

                      return (
                        <tr key={row.row_index} className="hover:bg-[#121416]/50 transition-colors">
                          <td className="py-2.5 px-4 font-mono text-[#6e727a]">{row.row_index}</td>
                          <td className="py-2.5 px-4 font-mono font-medium text-white">{row.client_id}</td>
                          <td className="py-2.5 px-4 font-mono text-[#a1a4a5]">{row.limit_bal.toLocaleString()} ₽</td>
                          <td className="py-2.5 px-4 font-mono text-[#a1a4a5]">{row.age} лет</td>
                          <td className="py-2.5 px-4 font-mono font-bold text-white">{row.default_percentage}%</td>
                          <td className="py-2.5 px-4">
                            <span className="inline-flex items-center gap-1.5 font-mono text-white text-[11px]">
                              <span className="w-1.5 h-1.5 rounded-full" style={{ backgroundColor: dotColor }}></span>
                              {row.risk_category}
                            </span>
                          </td>
                          <td className="py-2.5 px-4 text-[#a1a4a5] truncate max-w-xs">{row.recommendation}</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
