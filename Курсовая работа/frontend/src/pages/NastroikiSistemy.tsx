import React, { useState, useEffect } from 'react';
import { Save, CheckCircle2, Server, Sliders, Cpu, RefreshCw } from 'lucide-react';
import { api } from '../services/zaprosy_k_serveru';
import { SystemStatus } from '../types';

interface NastroikiSistemyProps {
  status: SystemStatus | null;
  onRefreshStatus: () => void;
}

export const NastroikiSistemy: React.FC<NastroikiSistemyProps> = ({ status, onRefreshStatus }) => {
  const [settings, setSettings] = useState({
    threshold_low: '0.20',
    threshold_high: '0.45',
    primary_model: 'CatBoostClassifier',
    ollama_url: 'http://127.0.0.1:11434',
    ollama_model: 'qwen2.5:1.5b',
    rag_top_k: '3'
  });

  const [isSaving, setIsSaving] = useState(false);
  const [saveSuccess, setSaveSuccess] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    loadSettings();
  }, []);

  const loadSettings = async () => {
    setErrorMsg(null);
    try {
      const data = await api.getSettings();
      setSettings(prev => ({ ...prev, ...data }));
    } catch (e: any) {
      console.error(e);
      setErrorMsg(e?.message || 'Не удалось загрузить настройки с сервера.');
    }
  };

  const handleChange = (key: string, val: string) => {
    setSettings(prev => ({ ...prev, [key]: val }));
    setSaveSuccess(false);
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsSaving(true);
    setErrorMsg(null);
    try {
      await api.updateSettings(settings);
      setSaveSuccess(true);
      onRefreshStatus();
      setTimeout(() => setSaveSuccess(false), 3000);
    } catch (e: any) {
      console.error(e);
      setErrorMsg(e?.message || 'Не удалось сохранить настройки.');
    } finally {
      setIsSaving(false);
    }
  };

  const lowPct = Math.round(parseFloat(settings.threshold_low || '0.2') * 100);
  const highPct = Math.round(parseFloat(settings.threshold_high || '0.45') * 100);

  return (
    <div className="max-w-[1000px] mx-auto px-6 py-10 space-y-8 animate-fade-in">
      <div className="pb-6 border-b border-[#292d30]">
        <div className="flex items-center gap-2 mb-2">
          <span className="w-1.5 h-1.5 rounded-full bg-[#9281f7]"></span>
          <span className="text-xs font-mono text-[#a1a4a5] uppercase tracking-wider">Системные параметры</span>
        </div>
        <h1 className="font-editorial text-3xl md:text-4xl text-white font-normal tracking-tight">
          Параметры и <span className="italic font-light text-[#f0f0f0]">конфигурация</span>
        </h1>
        <p className="text-xs text-[#a1a4a5] mt-1 font-sans">
          Пороги отсечения, выбор модели скоринга по умолчанию и настройки подключения Ollama
        </p>
      </div>

      {errorMsg && (
        <div className="p-4 rounded-[8px] border border-[#ff6465]/40 bg-[#ff6465]/10 text-xs font-mono text-[#ff9592] flex items-center justify-between gap-3">
          <span>[Ошибка]: {errorMsg}</span>
          <button
            type="button"
            onClick={loadSettings}
            className="px-3 py-1 rounded-[6px] border border-[#ff6465]/40 hover:bg-[#ff6465]/15 transition-colors cursor-pointer shrink-0"
          >
            Повторить
          </button>
        </div>
      )}

      {saveSuccess && (
        <div className="p-4 rounded-[6px] bg-[#000000] border border-[#3ad389]/40 text-[#3ad389] text-xs font-mono flex items-center gap-2 animate-fade-in">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          <span>Параметры системы успешно обновлены в хранилище SQLite.</span>
        </div>
      )}

      <form onSubmit={handleSave} className="space-y-6">
        <div className="p-6 rounded-[16px] border border-[#292d30] bg-[#000000] space-y-5">
          <div className="flex items-center justify-between border-b border-[#292d30] pb-3">
            <h3 className="text-xs font-mono uppercase tracking-wider text-[#a1a4a5] flex items-center gap-2">
              <Sliders className="w-3.5 h-3.5 text-[#9281f7]" />
              <span>1. Пороги отсечения кредитного риска (Risk Cut-off Thresholds)</span>
            </h3>
            <span className="text-[10px] font-mono text-[#6e727a]">Базель II/III</span>
          </div>

          <p className="text-xs text-[#a1a4a5] font-sans leading-relaxed">
            Пороговые значения вероятности невозврата (PD), определяющие отнесение заявки к одной из трёх зон риска: автоматическое одобрение, дополнительная проверка или отказ.
          </p>

          <div className="space-y-2 pt-1">
            <div className="h-3 w-full rounded-full overflow-hidden flex bg-[#16181a] border border-[#292d30]">
              <div
                className="bg-[#3ad389] transition-all"
                style={{ width: `${lowPct}%` }}
              />
              <div
                className="bg-[#ffca16] transition-all"
                style={{ width: `${highPct - lowPct}%` }}
              />
              <div
                className="bg-[#ff9592] transition-all"
                style={{ width: `${100 - highPct}%` }}
              />
            </div>

            <div className="flex flex-wrap justify-between text-[11px] font-mono pt-1 text-[#6e727a]">
              <span className="flex items-center gap-1.5">
                <span className="w-1.5 h-1.5 rounded-full bg-[#3ad389]"></span>
                <span className="text-[#f0f0f0]">0 &ndash; {lowPct}%: Низкий риск (Одобрено)</span>
              </span>
              <span className="flex items-center gap-1.5">
                <span className="w-1.5 h-1.5 rounded-full bg-[#ffca16]"></span>
                <span className="text-[#f0f0f0]">{lowPct} &ndash; {highPct}%: Умеренный риск (Проверка)</span>
              </span>
              <span className="flex items-center gap-1.5">
                <span className="w-1.5 h-1.5 rounded-full bg-[#ff9592]"></span>
                <span className="text-[#f0f0f0]">&gt; {highPct}%: Высокий риск (Отказ)</span>
              </span>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-2">
            <div>
              <label className="text-xs text-[#a1a4a5] block mb-1.5 font-mono">
                Верхний предел зоны низкого риска (0.05 &ndash; 0.35)
              </label>
              <input
                type="number"
                step="0.01"
                min="0.05"
                max="0.35"
                value={settings.threshold_low}
                onChange={(e) => handleChange('threshold_low', e.target.value)}
                className="w-full bg-[#000000] border border-[#292d30] rounded-[6px] px-3.5 py-2 text-xs text-white font-mono focus:outline-none focus:border-white transition-colors"
              />
              <span className="text-[10px] font-mono text-[#6e727a] mt-1 block">Текущий порог: {lowPct}%</span>
            </div>

            <div>
              <label className="text-xs text-[#a1a4a5] block mb-1.5 font-mono">
                Нижний предел зоны высокого риска (0.35 &ndash; 0.70)
              </label>
              <input
                type="number"
                step="0.01"
                min="0.35"
                max="0.70"
                value={settings.threshold_high}
                onChange={(e) => handleChange('threshold_high', e.target.value)}
                className="w-full bg-[#000000] border border-[#292d30] rounded-[6px] px-3.5 py-2 text-xs text-white font-mono focus:outline-none focus:border-white transition-colors"
              />
              <span className="text-[10px] font-mono text-[#6e727a] mt-1 block">Текущий порог: {highPct}%</span>
            </div>
          </div>
        </div>

        <div className="p-6 rounded-[16px] border border-[#292d30] bg-[#000000] space-y-4">
          <div className="flex items-center justify-between border-b border-[#292d30] pb-3">
            <h3 className="text-xs font-mono uppercase tracking-wider text-[#a1a4a5] flex items-center gap-2">
              <Cpu className="w-3.5 h-3.5 text-[#9281f7]" />
              <span>2. Основная модель скоринга</span>
            </h3>
            <span className="text-[10px] font-mono text-[#6e727a]">ROC-AUC: 0.7782</span>
          </div>

          <div>
            <label className="text-xs text-[#a1a4a5] block mb-1.5">Алгоритм по умолчанию для инференса и SHAP</label>
            <select
              value={settings.primary_model}
              onChange={(e) => handleChange('primary_model', e.target.value)}
              className="w-full bg-[#000000] border border-[#292d30] rounded-[6px] px-3.5 py-2 text-xs text-white font-mono focus:outline-none focus:border-white transition-colors"
            >
              <option value="CatBoostClassifier">CatBoostClassifier (Основная модель, ROC-AUC 0.7782, Recall 62.09%)</option>
              <option value="Random Forest">Random Forest Classifier (ROC-AUC 0.7769)</option>
              <option value="Logistic Regression">Logistic Regression (Базовый бенчмарк, ROC-AUC 0.7252)</option>
            </select>
            <span className="text-[10px] font-mono text-[#6e727a] mt-1.5 block">
              Модель используется для расчёта вероятности дефолта при одиночном и пакетном скоринге.
            </span>
          </div>
        </div>

        <div className="p-6 rounded-[16px] border border-[#292d30] bg-[#000000] space-y-4">
          <div className="flex items-center justify-between border-b border-[#292d30] pb-3">
            <h3 className="text-xs font-mono uppercase tracking-wider text-[#a1a4a5] flex items-center gap-2">
              <Server className="w-3.5 h-3.5 text-[#9281f7]" />
              <span>3. Локальный LLM-движок (Ollama)</span>
            </h3>
            {status?.ollama?.is_online ? (
              <span className="text-xs text-[#3ad389] font-mono flex items-center gap-1.5">
                <span className="w-1.5 h-1.5 rounded-full bg-[#3ad389] animate-pulse"></span>
                Онлайн
              </span>
            ) : (
              <span className="text-xs text-[#ffca16] font-mono flex items-center gap-1.5">
                <span className="w-1.5 h-1.5 rounded-full bg-[#ffca16]"></span>
                Оффлайн (активен Expert Engine)
              </span>
            )}
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="text-xs text-[#a1a4a5] block mb-1.5 font-mono">URL сервера Ollama</label>
              <input
                type="text"
                value={settings.ollama_url}
                onChange={(e) => handleChange('ollama_url', e.target.value)}
                className="w-full bg-[#000000] border border-[#292d30] rounded-[6px] px-3.5 py-2 text-xs text-white font-mono focus:outline-none focus:border-white transition-colors"
              />
            </div>

            <div>
              <label className="text-xs text-[#a1a4a5] block mb-1.5 font-mono">Имя модели (Model Name)</label>
              <input
                type="text"
                value={settings.ollama_model}
                onChange={(e) => handleChange('ollama_model', e.target.value)}
                placeholder="qwen2.5:1.5b"
                className="w-full bg-[#000000] border border-[#292d30] rounded-[6px] px-3.5 py-2 text-xs text-white font-mono focus:outline-none focus:border-white transition-colors"
              />
            </div>
          </div>

          <div className="p-3.5 rounded-[6px] border border-[#292d30] bg-[#000000] text-xs font-mono flex items-center justify-between">
            <span className="text-[#a1a4a5]">{status?.ollama?.message || 'Статус проверяется...'}</span>
            <button
              type="button"
              onClick={onRefreshStatus}
              className="text-white hover:text-[#9281f7] inline-flex items-center gap-1 text-[11px] transition-colors"
            >
              <RefreshCw className="w-3 h-3" />
              <span>Проверить соединение</span>
            </button>
          </div>
        </div>

        <div className="flex justify-end pt-2">
          <button
            type="submit"
            disabled={isSaving}
            className="btn-solid-white py-3 px-6 text-xs"
          >
            <Save className="w-3.5 h-3.5" />
            <span>{isSaving ? 'Сохранение...' : 'Применить настройки'}</span>
          </button>
        </div>
      </form>
    </div>
  );
};
