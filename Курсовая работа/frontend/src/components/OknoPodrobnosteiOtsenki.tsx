import React from 'react';
import { X, Bot, ArrowUpRight, ArrowDownRight } from 'lucide-react';
import { EvaluationItem } from '../types';

interface OknoPodrobnosteiOtsenkiProps {
  item: EvaluationItem | null;
  onClose: () => void;
  onExplainWithAI: (item: EvaluationItem) => void;
}

export const OknoPodrobnosteiOtsenki: React.FC<OknoPodrobnosteiOtsenkiProps> = ({ item, onClose, onExplainWithAI }) => {
  if (!item) return null;

  const isLow = item.risk_category === 'Низкий';
  const isMod = item.risk_category === 'Средний';
  const dotColor = isLow ? '#3ad389' : isMod ? '#ffca16' : '#ff6465';

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/85 backdrop-blur-[20px] animate-fade-in">
      <div className="bg-[#000000] border border-[#292d30] w-full max-w-3xl rounded-[16px] overflow-hidden flex flex-col max-h-[90vh]">
        <div className="px-6 py-5 border-b border-[#292d30] flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-[6px] border border-[#292d30] bg-[#000000] flex items-center justify-center">
              <span className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: dotColor }} />
            </div>
            <div>
              <h3 className="text-base font-sans font-medium text-white flex items-center gap-2">
                <span>{item.borrower_name}</span>
                <span className="text-xs font-mono text-[#6e727a]">({item.application_id})</span>
              </h3>
              <p className="text-xs text-[#a1a4a5] font-mono mt-0.5">
                {new Date(item.created_at).toLocaleString('ru-RU')} • Модель: {item.model_used}
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-[6px] text-[#a1a4a5] hover:text-white hover:bg-[#16191b] border border-transparent hover:border-[#292d30] transition-colors"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="p-6 overflow-y-auto space-y-6">
          <div className="grid grid-cols-3 border border-[#292d30] rounded-[16px] overflow-hidden divide-x divide-[#292d30] bg-black">
            <div className="p-4">
              <span className="text-[11px] font-mono text-[#6e727a] uppercase tracking-wider block mb-1">
                Вероятность дефолта (PD)
              </span>
              <div className="text-2xl font-mono font-medium text-white">
                {(item.default_probability * 100).toFixed(2)}%
              </div>
              <div className="text-[11px] text-[#a1a4a5] mt-1 font-mono">Оценка риска</div>
            </div>

            <div className="p-4">
              <span className="text-[11px] font-mono text-[#6e727a] uppercase tracking-wider block mb-1">
                Категория риска
              </span>
              <div className="mt-1 flex items-center gap-2">
                <span className="w-2 h-2 rounded-full" style={{ backgroundColor: dotColor }} />
                <span className="text-lg font-mono font-medium text-white">
                  {item.risk_category} риск
                </span>
              </div>
              <div className="text-[11px] text-[#a1a4a5] mt-1 font-mono">Классификатор</div>
            </div>

            <div className="p-4">
              <span className="text-[11px] font-mono text-[#6e727a] uppercase tracking-wider block mb-1">
                Кредитный лимит
              </span>
              <div className="text-2xl font-mono font-medium text-white">
                {item.limit_bal.toLocaleString()} ₽
              </div>
              <div className="text-[11px] text-[#a1a4a5] mt-1 font-mono">Возраст: {item.age} лет</div>
            </div>
          </div>

          {item.decision_notes && (
            <div className="p-4 rounded-[16px] border border-[#292d30] bg-[#050608] text-xs">
              <span className="text-[11px] uppercase tracking-wider text-[#9281f7] font-mono block mb-1">
                Заключение андеррайтинга
              </span>
              <p className="text-[#f0f0f0] font-sans leading-relaxed">{item.decision_notes}</p>
            </div>
          )}

          {item.shap_factors && item.shap_factors.length > 0 && (
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <h4 className="text-xs font-mono uppercase tracking-wider text-[#6e727a]">
                  Декомпозиция решения (SHAP TreeExplainer)
                </h4>
                <span className="text-[11px] font-mono text-[#a1a4a5]">Вклад факторов в прогноз</span>
              </div>

              <div className="border border-[#292d30] rounded-[16px] p-4 bg-black divide-y divide-[#1c1f22]">
                {item.shap_factors.map((factor, idx) => {
                  const isRiskIncreasing = factor.impact > 0;
                  return (
                    <div key={idx} className="py-2.5 first:pt-0 last:pb-0 flex items-center justify-between text-xs">
                      <div className="flex items-center gap-2 max-w-[65%]">
                        {isRiskIncreasing ? (
                          <ArrowUpRight className="w-3.5 h-3.5 text-[#ff6465] shrink-0" />
                        ) : (
                          <ArrowDownRight className="w-3.5 h-3.5 text-[#3ad389] shrink-0" />
                        )}
                        <span className="text-[#f0f0f0] font-medium truncate" title={factor.name}>
                          {factor.name}
                        </span>
                        <span className="text-[#6e727a] font-mono text-[11px]">
                          ({factor.feature}={factor.value})
                        </span>
                      </div>

                      <div className="flex items-center gap-3">
                        <div className="w-20 bg-[#16191b] h-1 rounded-full overflow-hidden flex items-center">
                          <div
                            className={`h-full ${isRiskIncreasing ? 'bg-[#ff6465]' : 'bg-[#3ad389]'}`}
                            style={{ width: `${Math.min(100, Math.abs(factor.impact) * 200)}%` }}
                          />
                        </div>
                        <span className={`font-mono text-xs w-16 text-right font-medium ${
                          isRiskIncreasing ? 'text-[#ff6465]' : 'text-[#3ad389]'
                        }`}>
                          {factor.impact > 0 ? `+${factor.impact.toFixed(4)}` : factor.impact.toFixed(4)}
                        </span>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          )}
        </div>

        <div className="px-6 py-4 border-t border-[#292d30] flex items-center justify-between">
          <button
            onClick={onClose}
            className="btn-ghost text-xs"
          >
            Закрыть
          </button>

          <button
            onClick={() => {
              onClose();
              onExplainWithAI(item);
            }}
            className="btn-solid-white text-xs"
          >
            <Bot className="w-4 h-4 text-[#9281f7]" />
            <span>Объяснить результат с помощью AI</span>
          </button>
        </div>
      </div>
    </div>
  );
};
