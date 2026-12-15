import React, { useState, useEffect } from 'react';
import { Award } from 'lucide-react';
import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  BarChart,
  Bar
} from 'recharts';
import { api } from '../services/zaprosy_k_serveru';
import { ModelAnalytics } from '../types';

export const AnalitikaModeley: React.FC = () => {
  const [data, setData] = useState<ModelAnalytics | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedCMModel, setSelectedCMModel] = useState<string>('CatBoostClassifier');

  useEffect(() => {
    loadAnalytics();
  }, []);

  const loadAnalytics = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const res = await api.getModelAnalytics();
      setData(res);
    } catch (e: any) {
      console.error(e);
      setError(e?.message || 'Не удалось загрузить аналитику ML-моделей.');
    } finally {
      setIsLoading(false);
    }
  };

  if (isLoading) {
    return (
      <div className="max-w-[1360px] mx-auto px-6 py-20 flex items-center justify-center min-h-[60vh]">
        <div className="flex flex-col items-center gap-3">
          <div className="w-6 h-6 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
          <span className="text-xs text-[#a1a4a5] font-mono">Загрузка аналитики ML-моделей...</span>
        </div>
      </div>
    );
  }

  if (!data) {
    return (
      <div className="max-w-[1360px] mx-auto px-6 py-20 flex items-center justify-center min-h-[60vh]">
        <div className="max-w-md w-full border border-[#292d30] rounded-[12px] bg-[#0a0a0a] p-8 text-center space-y-4">
          <h2 className="font-editorial text-2xl text-white">Аналитика ML-моделей недоступна</h2>
          <p className="text-xs font-mono text-[#a1a4a5] leading-relaxed">
            {error || 'Не удалось получить метрики моделей от Backend сервера.'}
          </p>
          <button
            onClick={loadAnalytics}
            className="h-9 px-4 rounded-[6px] border border-[#292d30] hover:border-white text-xs font-mono text-white transition-colors cursor-pointer"
          >
            Повторить попытку
          </button>
        </div>
      </div>
    );
  }

  const rocPlotData: any[] = [];
  const catPoints = data.roc_curves['CatBoostClassifier'] || [];
  const rfPoints = data.roc_curves['Random Forest'] || [];
  const lrPoints = data.roc_curves['Logistic Regression'] || [];

  for (let i = 0; i < catPoints.length; i++) {
    rocPlotData.push({
      fpr: catPoints[i]?.fpr ?? i / catPoints.length,
      CatBoost: catPoints[i]?.tpr,
      RandomForest: rfPoints[i]?.tpr,
      LogisticRegression: lrPoints[i]?.tpr,
      baseline: catPoints[i]?.fpr
    });
  }

  const activeCM = data.confusion_matrices[selectedCMModel] || data.confusion_matrices['CatBoostClassifier'];

  return (
    <div className="max-w-[1360px] mx-auto px-6 py-10 space-y-8 animate-fade-in">
      <div className="pb-6 border-b border-[#292d30]">
        <div className="flex items-center gap-2 mb-2">
          <span className="w-1.5 h-1.5 rounded-full bg-[#9281f7]"></span>
          <span className="text-xs font-mono text-[#a1a4a5] uppercase tracking-wider">Моделирование и валидация</span>
        </div>
        <h1 className="font-editorial text-3xl md:text-4xl text-white font-normal tracking-tight">
          Сравнительный анализ <span className="italic font-light text-[#f0f0f0]">ML-моделей</span>
        </h1>
        <p className="text-xs text-[#a1a4a5] mt-1 font-sans">
          Качество алгоритмов бинарной классификации кредитного риска на датасете UCI Credit Card
        </p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="p-5 rounded-[16px] border border-[#292d30] bg-[#000000]">
          <span className="text-[11px] font-mono text-[#6e727a] uppercase tracking-wider block mb-2">
            Датасет исследования
          </span>
          <div className="text-xl font-editorial font-bold text-white">
            UCI Credit Card
          </div>
          <div className="text-xs font-mono text-[#a1a4a5] mt-1">
            Тайваньский банковский пул
          </div>
        </div>

        <div className="p-5 rounded-[16px] border border-[#292d30] bg-[#000000]">
          <span className="text-[11px] font-mono text-[#6e727a] uppercase tracking-wider block mb-2">
            Объём выборки
          </span>
          <div className="text-xl font-mono font-bold text-white">
            {data.dataset_info.total_records.toLocaleString()}
          </div>
          <div className="text-xs font-mono text-[#a1a4a5] mt-1">
            Train: {data.dataset_info.train_records} &bull; Test: {data.dataset_info.test_records}
          </div>
        </div>

        <div className="p-5 rounded-[16px] border border-[#292d30] bg-[#000000]">
          <span className="text-[11px] font-mono text-[#6e727a] uppercase tracking-wider block mb-2">
            Признаковое пространство
          </span>
          <div className="text-xl font-mono font-bold text-white">
            {data.dataset_info.num_features} фичей
          </div>
          <div className="text-xs font-mono text-[#9281f7] mt-1">
            23 исходных + 6 синтезированных
          </div>
        </div>

        <div className="p-5 rounded-[16px] border border-[#292d30] bg-[#000000]">
          <span className="text-[11px] font-mono text-[#6e727a] uppercase tracking-wider block mb-2">
            Дисбаланс классов
          </span>
          <div className="text-xl font-mono font-bold text-white">
            {data.dataset_info.class_distribution.default_percentage}% дефолтов
          </div>
          <div className="text-xs font-mono text-[#a1a4a5] mt-1">
            Взвешивание: Balanced Weights
          </div>
        </div>
      </div>

      <div className="p-6 rounded-[16px] border border-[#292d30] bg-[#000000] flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
        <div className="flex items-start gap-4">
          <div className="w-10 h-10 rounded-[6px] border border-[#292d30] flex items-center justify-center text-white shrink-0">
            <Award className="w-5 h-5 text-[#9281f7]" />
          </div>
          <div>
            <div className="flex flex-wrap items-center gap-2.5">
              <h3 className="text-sm font-semibold text-white">Основной алгоритм системы: {data.primary_model}</h3>
              <span className="px-2 py-0.5 text-[10px] font-mono text-[#3ad389] border border-[#3ad389]/40 rounded-[4px]">
                ОСНОВНАЯ МОДЕЛЬ
              </span>
            </div>
            <p className="text-xs text-[#a1a4a5] mt-1.5 leading-relaxed max-w-3xl font-sans">
              {data.primary_reason}
            </p>
          </div>
        </div>
      </div>

      <div className="rounded-[16px] border border-[#292d30] bg-[#000000] overflow-hidden">
        <div className="p-6 border-b border-[#292d30] flex flex-col sm:flex-row sm:items-center justify-between gap-2">
          <div>
            <h3 className="text-sm font-semibold text-white">
              Метрики качества на отложенной выборке (Test Split 20%, 6 000 клиентов)
            </h3>
            <p className="text-xs font-mono text-[#6e727a] mt-0.5">
              Фиксированный random_state=42 &bull; Стратифицированное разбиение без утечки данных
            </p>
          </div>
          <span className="text-[11px] font-mono text-[#a1a4a5]">
            Единая нормализация StandardScaler
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-[#000000] text-[#6e727a] uppercase font-mono text-[10px] tracking-wider border-b border-[#292d30]">
              <tr>
                <th className="py-3 px-6 font-normal">Алгоритм ML</th>
                <th className="py-3 px-6 font-normal">ROC-AUC</th>
                <th className="py-3 px-6 font-normal">Recall (Дефолт)</th>
                <th className="py-3 px-6 font-normal">F1-Score</th>
                <th className="py-3 px-6 font-normal">Precision</th>
                <th className="py-3 px-6 font-normal">Accuracy</th>
                <th className="py-3 px-6 font-normal">Обучение</th>
                <th className="py-3 px-6 font-normal">Инференс</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#292d30] font-mono">
              {data.models.map((m) => (
                <tr
                  key={m.name}
                  className={`hover:bg-[#121416]/60 transition-colors ${
                    m.is_best ? 'bg-[#141618]/30' : ''
                  }`}
                >
                  <td className="py-3.5 px-6 font-sans font-medium text-white flex items-center gap-2">
                    {m.name}
                    {m.is_best && (
                      <span className="px-1.5 py-0.5 rounded-[4px] text-[10px] font-mono border border-white text-white">
                        Best
                      </span>
                    )}
                  </td>
                  <td className="py-3.5 px-6 text-white font-bold text-sm">
                    {m.roc_auc.toFixed(4)}
                  </td>
                  <td className="py-3.5 px-6 text-[#9281f7] font-medium">
                    {(m.recall * 100).toFixed(2)}%
                  </td>
                  <td className="py-3.5 px-6 text-[#a1a4a5]">
                    {m.f1_score.toFixed(4)}
                  </td>
                  <td className="py-3.5 px-6 text-[#a1a4a5]">
                    {(m.precision * 100).toFixed(2)}%
                  </td>
                  <td className="py-3.5 px-6 text-[#a1a4a5]">
                    {(m.accuracy * 100).toFixed(2)}%
                  </td>
                  <td className="py-3.5 px-6 text-[#6e727a]">
                    {m.train_time_sec} сек
                  </td>
                  <td className="py-3.5 px-6 text-[#6e727a]">
                    {m.infer_time_ms_per_sample} мс
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="p-6 rounded-[16px] border border-[#292d30] bg-[#000000]">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="text-sm font-semibold text-white">ROC-кривые моделей</h3>
              <p className="text-xs font-mono text-[#6e727a]">True Positive Rate vs False Positive Rate</p>
            </div>
            <span className="text-xs font-mono text-white border border-[#292d30] px-2 py-0.5 rounded-[4px]">
              CatBoost AUC 0.778
            </span>
          </div>

          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={rocPlotData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#292d30" />
                <XAxis dataKey="fpr" stroke="#6e727a" fontSize={11} fontFamily="monospace" />
                <YAxis stroke="#6e727a" fontSize={11} fontFamily="monospace" />
                <Tooltip
                  contentStyle={{ backgroundColor: '#000000', borderColor: '#292d30', borderRadius: '6px', fontSize: '11px', fontFamily: 'monospace' }}
                />
                <Legend wrapperStyle={{ fontSize: '11px', fontFamily: 'monospace', paddingTop: '10px' }} />
                <Line type="monotone" dataKey="CatBoost" stroke="#ffffff" strokeWidth={2} dot={false} name="CatBoost (0.778)" />
                <Line type="monotone" dataKey="RandomForest" stroke="#9281f7" strokeWidth={1.5} dot={false} name="Random Forest (0.777)" />
                <Line type="monotone" dataKey="LogisticRegression" stroke="#6e727a" strokeWidth={1} dot={false} name="LogReg (0.725)" />
                <Line type="monotone" dataKey="baseline" stroke="#292d30" strokeDasharray="4 4" dot={false} name="Случайный выбор" />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="p-6 rounded-[16px] border border-[#292d30] bg-[#000000] flex flex-col justify-between">
          <div>
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-4">
              <div>
                <h3 className="text-sm font-semibold text-white">Матрица ошибок (Confusion Matrix)</h3>
                <p className="text-xs font-mono text-[#6e727a]">Распределение классификации 6 000 тестов</p>
              </div>

              <div className="flex bg-[#000000] p-0.5 rounded-[6px] border border-[#292d30] text-xs">
                {['CatBoostClassifier', 'Random Forest', 'Logistic Regression'].map((m) => (
                  <button
                    key={m}
                    onClick={() => setSelectedCMModel(m)}
                    className={`px-2.5 py-1 rounded-[4px] text-[11px] font-mono transition-colors ${
                      selectedCMModel === m ? 'bg-[#181a1c] text-white border border-[#292d30]' : 'text-[#6e727a] hover:text-[#a1a4a5]'
                    }`}
                  >
                    {m.replace('Classifier', '')}
                  </button>
                ))}
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3 font-mono my-2">
              <div className="p-4 rounded-[8px] border border-[#292d30] bg-[#000000] text-center">
                <span className="text-[10px] text-[#3ad389] uppercase tracking-wider block mb-1">True Negative (TN)</span>
                <div className="text-2xl font-bold text-white">{activeCM?.tn?.toLocaleString()}</div>
                <div className="text-[10px] text-[#6e727a] mt-1 font-sans">Верно одобрен надёжный заёмщик</div>
              </div>

              <div className="p-4 rounded-[8px] border border-[#292d30] bg-[#000000] text-center">
                <span className="text-[10px] text-[#ffca16] uppercase tracking-wider block mb-1">False Positive (FP, Ошибка I)</span>
                <div className="text-2xl font-bold text-white">{activeCM?.fp?.toLocaleString()}</div>
                <div className="text-[10px] text-[#6e727a] mt-1 font-sans">Ложный отказ надёжному заёмщику</div>
              </div>

              <div className="p-4 rounded-[8px] border border-[#ff9592]/50 bg-[#000000] text-center">
                <span className="text-[10px] text-[#ff9592] uppercase tracking-wider block mb-1">False Negative (FN, Ошибка II)</span>
                <div className="text-2xl font-bold text-[#ff9592]">{activeCM?.fn?.toLocaleString()}</div>
                <div className="text-[10px] text-[#ff9592]/70 mt-1 font-sans">Пропуск дефолтного клиента (Критично)</div>
              </div>

              <div className="p-4 rounded-[8px] border border-[#292d30] bg-[#000000] text-center">
                <span className="text-[10px] text-[#9281f7] uppercase tracking-wider block mb-1">True Positive (TP)</span>
                <div className="text-2xl font-bold text-white">{activeCM?.tp?.toLocaleString()}</div>
                <div className="text-[10px] text-[#6e727a] mt-1 font-sans">Верно выявлен проблемный заёмщик</div>
              </div>
            </div>
          </div>

          <p className="text-[11px] text-[#6e727a] font-sans italic text-center mt-3">
            В кредитном риск-менеджменте стоимость ошибки II рода (FN) в 4&ndash;6 раз выше упущенной прибыли от ошибки I рода (FP).
          </p>
        </div>
      </div>

      <div className="p-6 rounded-[16px] border border-[#292d30] bg-[#000000]">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between mb-4 gap-2">
          <div>
            <h3 className="text-sm font-semibold text-white">
              Глобальная важность признаков (Global SHAP Feature Importance)
            </h3>
            <p className="text-xs font-mono text-[#6e727a]">
              Среднее абсолютное влияние характеристик на логарифм шансов дефолта (CatBoost TreeExplainer)
            </p>
          </div>
          <span className="text-xs font-mono text-[#a1a4a5]">Топ-12 ключевых маркеров</span>
        </div>

        <div className="h-80">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={data.global_shap.slice(0, 12)}
              layout="vertical"
              margin={{ top: 10, right: 30, left: 160, bottom: 0 }}
            >
              <CartesianGrid strokeDasharray="3 3" stroke="#292d30" horizontal={false} />
              <XAxis type="number" stroke="#6e727a" fontSize={11} fontFamily="monospace" />
              <YAxis
                type="category"
                dataKey="name"
                stroke="#a1a4a5"
                fontSize={11}
                fontFamily="monospace"
                width={150}
              />
              <Tooltip
                contentStyle={{ backgroundColor: '#000000', borderColor: '#292d30', borderRadius: '6px', fontSize: '11px', fontFamily: 'monospace' }}
              />
              <Bar dataKey="importance" fill="#f0f0f0" radius={[0, 4, 4, 0]} name="SHAP Value" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
};
