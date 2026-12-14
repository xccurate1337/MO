import React from 'react';
import { ArrowUpRight, Menu, X } from 'lucide-react';
import { SystemStatus } from '../types';

interface NavbarProps {
  currentTab: string;
  setCurrentTab: (tab: string) => void;
  status: SystemStatus | null;
  onQuickScore: () => void;
}

export const Navbar: React.FC<NavbarProps> = ({
  currentTab,
  setCurrentTab,
  status: _status,
  onQuickScore
}) => {
  const [mobileMenuOpen, setMobileMenuOpen] = React.useState(false);

  const navItems = [
    { id: 'dashboard', label: 'Обзор и аналитика' },
    { id: 'scoring', label: 'Оценка заёмщика' },
    { id: 'analytics', label: 'ML-модели' },
    { id: 'assistant', label: 'AI-ассистент' },
    { id: 'history', label: 'История' },
    { id: 'knowledge', label: 'База знаний (RAG)' },
    { id: 'settings', label: 'Настройки' },
  ];

  return (
    <header className="sticky top-0 z-50 w-full bg-[#000000]/80 backdrop-blur-[20px] border-b border-[#292d30]">
      <div className="max-w-[1440px] mx-auto px-6 h-16 flex items-center justify-between gap-4">
        <div className="flex items-center shrink-0">
          <button
            onClick={() => setCurrentTab('dashboard')}
            className="flex items-center gap-2.5 text-left group cursor-pointer select-none"
            title="VEYRA Главная"
          >
            <div className="w-7 h-7 rounded-[6px] border border-[#292d30] bg-[#000000] flex items-center justify-center transition-colors group-hover:border-[#f0f0f0]">
              <span className="font-serif italic font-bold text-xs text-white leading-none">V</span>
            </div>
            <span className="font-sans font-semibold tracking-tight text-white text-base leading-none">
              VEYRA
            </span>
          </button>
        </div>

        <nav className="hidden lg:flex items-center justify-center gap-1 xl:gap-1.5">
          {navItems.map((item) => {
            const isActive = currentTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => setCurrentTab(item.id)}
                className={`h-9 px-3 xl:px-3.5 rounded-[6px] text-xs xl:text-[13px] font-sans font-medium transition-colors duration-150 inline-flex items-center justify-center text-center cursor-pointer select-none whitespace-nowrap border ${
                  isActive
                    ? 'text-white bg-white/[0.08] border-[#292d30]'
                    : 'text-[#a1a4a5] hover:text-white hover:bg-white/[0.04] border-transparent'
                }`}
              >
                {item.label}
              </button>
            );
          })}
        </nav>

        <div className="hidden sm:flex items-center justify-end shrink-0">
          <button
            onClick={onQuickScore}
            className="h-9 px-4 rounded-[6px] border border-[#292d30] hover:border-white text-[13px] font-sans font-medium text-white transition-colors duration-150 inline-flex items-center justify-center gap-1.5 shrink-0 bg-transparent cursor-pointer select-none group"
          >
            <span>Оценить заёмщика</span>
            <ArrowUpRight className="w-3.5 h-3.5 text-[#a1a4a5] group-hover:text-white transition-colors" />
          </button>
        </div>

        <button
          onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
          className="lg:hidden p-2 text-[#a1a4a5] hover:text-white"
          aria-label="Переключить меню"
        >
          {mobileMenuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
        </button>
      </div>

      {mobileMenuOpen && (
        <div className="lg:hidden px-6 py-4 bg-[#000000] border-b border-[#292d30] space-y-2 animate-fade-in">
          {navItems.map((item) => (
            <button
              key={item.id}
              onClick={() => {
                setCurrentTab(item.id);
                setMobileMenuOpen(false);
              }}
              className={`block w-full text-left py-2 px-3 rounded-[6px] text-sm transition-colors ${
                currentTab === item.id
                  ? 'text-white font-medium bg-white/[0.08] border border-[#292d30]'
                  : 'text-[#a1a4a5] hover:text-white'
              }`}
            >
              {item.label}
            </button>
          ))}
          <div className="pt-3 border-t border-[#292d30]">
            <button
              onClick={() => {
                onQuickScore();
                setMobileMenuOpen(false);
              }}
              className="w-full h-9 rounded-[6px] border border-[#292d30] hover:border-white text-sm font-medium text-white transition-colors inline-flex items-center justify-center gap-2 bg-transparent"
            >
              <span>Оценить заёмщика</span>
              <ArrowUpRight className="w-4 h-4 text-[#a1a4a5]" />
            </button>
          </div>
        </div>
      )}
    </header>
  );
};
