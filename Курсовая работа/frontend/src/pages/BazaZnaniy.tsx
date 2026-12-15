import React, { useState, useEffect } from 'react';
import { UploadCloud, FileText, Trash2, Search, CheckCircle2, Sparkles } from 'lucide-react';
import { api } from '../services/zaprosy_k_serveru';
import { RAGDocument } from '../types';

export const BazaZnaniy: React.FC = () => {
  const [documents, setDocuments] = useState<RAGDocument[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isUploading, setIsUploading] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState<any[]>([]);
  const [isSearching, setIsSearching] = useState(false);
  const [message, setMessage] = useState<{ text: string; type: 'success' | 'error' } | null>(null);

  useEffect(() => {
    loadDocuments();
  }, []);

  const loadDocuments = async () => {
    setIsLoading(true);
    try {
      const res = await api.getRAGDocuments();
      setDocuments(res);
    } catch (e: any) {
      console.error(e);
      setMessage({ text: e?.message || 'Не удалось загрузить документы базы знаний (Backend недоступен).', type: 'error' });
    } finally {
      setIsLoading(false);
    }
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    if (!e.target.files || !e.target.files[0]) return;
    const file = e.target.files[0];

    setIsUploading(true);
    setMessage(null);
    try {
      const doc = await api.uploadRAGDocument(file);
      setDocuments(prev => [doc, ...prev]);
      setMessage({ text: `Документ «${file.name}» успешно проиндексирован (${doc.total_chunks} фрагментов).`, type: 'success' });
    } catch (err: any) {
      setMessage({ text: err.message || 'Ошибка загрузки файла', type: 'error' });
    } finally {
      setIsUploading(false);
    }
  };

  const handleDelete = async (id: number, name: string) => {
    if (!confirm(`Удалить документ «${name}» из базы знаний?`)) return;
    try {
      await api.deleteRAGDocument(id);
      setDocuments(prev => prev.filter(d => d.id !== id));
      setMessage({ text: 'Документ удалён.', type: 'success' });
    } catch (err: any) {
      setMessage({ text: err.message || 'Ошибка удаления', type: 'error' });
    }
  };

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!searchQuery.trim()) return;

    setIsSearching(true);
    try {
      const res = await api.testRAGQuery(searchQuery);
      setSearchResults(res.results || []);
    } catch (err: any) {
      console.error(err);
      setMessage({ text: err?.message || 'Ошибка выполнения поиска по базе знаний.', type: 'error' });
    } finally {
      setIsSearching(false);
    }
  };

  const formatFileSize = (bytes: number) => {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  };

  return (
    <div className="max-w-[1360px] mx-auto px-6 py-10 space-y-8 animate-fade-in">
      <div className="pb-6 border-b border-[#292d30]">
        <div className="flex items-center gap-2 mb-2">
          <span className="w-1.5 h-1.5 rounded-full bg-[#9281f7]"></span>
          <span className="text-xs font-mono text-[#a1a4a5] uppercase tracking-wider">Семантический контекст</span>
        </div>
        <h1 className="font-editorial text-3xl md:text-4xl text-white font-normal tracking-tight">
          База знаний и <span className="italic font-light text-[#f0f0f0]">RAG-индексация</span>
        </h1>
        <p className="text-xs text-[#a1a4a5] mt-1 font-sans">
          Регуляторные нормативы Базель II/III, методология кредитного скоринга и векторная база для ассистента
        </p>
      </div>

      {message && (
        <div className={`p-4 rounded-[6px] text-xs font-mono flex items-center gap-2 ${
          message.type === 'success'
            ? 'bg-[#000000] border border-[#3ad389]/40 text-[#3ad389]'
            : 'bg-[#000000] border border-[#ff9592]/40 text-[#ff9592]'
        }`}>
          {message.type === 'success' ? <CheckCircle2 className="w-4 h-4 shrink-0" /> : null}
          <span>{message.text}</span>
        </div>
      )}

      <div className="p-6 rounded-[16px] border border-[#292d30] bg-[#000000] flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h3 className="text-sm font-semibold text-white">Добавить документ в индекс</h3>
          <p className="text-xs text-[#a1a4a5] mt-1 font-sans max-w-xl">
            Поддерживаются форматы PDF, DOCX, TXT. Текст разбивается на фрагменты с перекрытием и индексируется для поиска по косинусному сходству.
          </p>
        </div>

        <label className="btn-solid-white cursor-pointer self-start md:self-auto">
          <UploadCloud className="w-3.5 h-3.5" />
          <span>{isUploading ? 'Индексация...' : 'Загрузить файл'}</span>
          <input
            type="file"
            accept=".pdf,.docx,.doc,.txt,.md"
            onChange={handleFileUpload}
            disabled={isUploading}
            className="hidden"
          />
        </label>
      </div>

      <div className="rounded-[16px] border border-[#292d30] bg-[#000000] overflow-hidden">
        <div className="p-6 border-b border-[#292d30] flex flex-col sm:flex-row sm:items-center justify-between gap-2">
          <div>
            <h3 className="text-sm font-semibold text-white">
              Индексированные документы ({documents.length})
            </h3>
            <p className="text-xs font-mono text-[#6e727a] mt-0.5">
              База знаний, используемая AI-ассистентом при подготовке ответов
            </p>
          </div>
          <div className="flex items-center gap-2 text-xs font-mono text-[#a1a4a5]">
            <span className="w-1.5 h-1.5 rounded-full bg-[#3ad389] animate-pulse"></span>
            <span>Семантический поиск активен</span>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-[#000000] text-[#6e727a] uppercase font-mono text-[10px] tracking-wider border-b border-[#292d30]">
              <tr>
                <th className="py-3 px-6 font-normal">Имя файла</th>
                <th className="py-3 px-6 font-normal">Тип</th>
                <th className="py-3 px-6 font-normal">Размер</th>
                <th className="py-3 px-6 font-normal">Фрагменты (Chunks)</th>
                <th className="py-3 px-6 font-normal">Дата загрузки</th>
                <th className="py-3 px-6 font-normal">Статус</th>
                <th className="py-3 px-6 text-right font-normal">Удалить</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#292d30] font-mono">
              {isLoading ? (
                <tr>
                  <td colSpan={7} className="py-12 text-center text-xs text-[#a1a4a5] font-mono">
                    <div className="inline-block w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin mr-2"></div>
                    Загрузка документов...
                  </td>
                </tr>
              ) : documents.length === 0 ? (
                <tr>
                  <td colSpan={7} className="py-12 text-center text-xs text-[#6e727a] font-mono">
                    Нет документов в базе знаний
                  </td>
                </tr>
              ) : (
                documents.map((doc) => (
                  <tr key={doc.id} className="hover:bg-[#121416]/60 transition-colors">
                    <td className="py-3.5 px-6 font-sans font-medium text-white flex items-center gap-2.5">
                      <FileText className="w-4 h-4 text-[#9281f7] shrink-0" />
                      <span>{doc.filename}</span>
                    </td>
                    <td className="py-3.5 px-6 uppercase text-[#6e727a] text-[10px]">
                      {doc.file_type}
                    </td>
                    <td className="py-3.5 px-6 text-[#a1a4a5]">
                      {formatFileSize(doc.file_size)}
                    </td>
                    <td className="py-3.5 px-6 text-white font-medium">
                      {doc.total_chunks} чанков
                    </td>
                    <td className="py-3.5 px-6 text-[#6e727a] text-[11px]">
                      {new Date(doc.uploaded_at).toLocaleString('ru-RU')}
                    </td>
                    <td className="py-3.5 px-6">
                      <span className="inline-flex items-center gap-1.5 text-[11px] text-[#3ad389]">
                        <span className="w-1.5 h-1.5 rounded-full bg-[#3ad389]"></span>
                        <span>{doc.status}</span>
                      </span>
                    </td>
                    <td className="py-3.5 px-6 text-right">
                      <button
                        onClick={() => handleDelete(doc.id, doc.filename)}
                        className="p-1 rounded-[4px] text-[#6e727a] hover:text-[#ff9592] hover:bg-[#ff9592]/10 transition-colors"
                        title="Удалить документ"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      <div className="p-6 rounded-[16px] border border-[#292d30] bg-[#000000] space-y-4">
        <div>
          <h3 className="text-sm font-semibold text-white flex items-center gap-2">
            <Sparkles className="w-4 h-4 text-[#9281f7]" />
            <span>Проверка поиска по базе знаний (RAG)</span>
          </h3>
          <p className="text-xs text-[#a1a4a5] mt-0.5 font-sans">
            Тестирование извлечения фрагментов и косинусного сходства (Cosine Similarity)
          </p>
        </div>

        <form onSubmit={handleSearch} className="flex flex-col sm:flex-row gap-3">
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Например: Базель III вероятность дефолта PD или CatBoost в скоринге..."
            className="flex-1 bg-[#000000] border border-[#292d30] rounded-[6px] px-4 py-2.5 text-xs text-white placeholder-[#6e727a] focus:outline-none focus:border-white transition-colors"
          />
          <button
            type="submit"
            disabled={isSearching || !searchQuery.trim()}
            className="btn-solid-white self-start sm:self-auto"
          >
            <Search className="w-3.5 h-3.5" />
            <span>Найти фрагменты</span>
          </button>
        </form>

        {searchResults.length > 0 && (
          <div className="space-y-3 pt-3">
            <span className="text-xs font-mono text-[#6e727a] block">
              Найдено релевантных фрагментов: {searchResults.length}
            </span>
            {searchResults.map((chunk, idx) => (
              <div key={idx} className="p-4 rounded-[8px] border border-[#292d30] bg-[#000000] space-y-2 text-xs">
                <div className="flex items-center justify-between font-mono text-[11px] pb-2 border-b border-[#292d30]">
                  <span className="text-[#9281f7] font-mono">{chunk.filename} &bull; чанк #{chunk.chunk_index}</span>
                  <span className="text-[#3ad389] font-mono">Cosine: {chunk.similarity_score}</span>
                </div>
                <p className="text-[#a1a4a5] leading-relaxed whitespace-pre-wrap font-sans">{chunk.content}</p>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
