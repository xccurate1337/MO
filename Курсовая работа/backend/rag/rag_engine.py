import os
import re
from datetime import datetime
import numpy as np
from typing import List, Dict, Any
import pypdf
import docx
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from ..database.db import get_db_connection

DOCS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "documents"))
os.makedirs(DOCS_DIR, exist_ok=True)


class RAGEngine:
    def __init__(self):
        self.vectorizer = TfidfVectorizer(max_features=5000, ngram_range=(1, 2))
        self.fitted = False
        self._sync_vector_index()

    def extract_text(self, file_path: str, file_type: str) -> str:
        """Извлекает текст из файлов PDF, DOCX или TXT."""
        ext = file_type.lower().replace(".", "")
        text = ""

        if ext == "pdf":
            reader = pypdf.PdfReader(file_path)
            for page in reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
        elif ext in ["docx", "doc"]:
            doc = docx.Document(file_path)
            for para in doc.paragraphs:
                if para.text:
                    text += para.text + "\n"
        else:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                text = f.read()

        return re.sub(r"\s+", " ", text).strip()

    def chunk_text(self, text: str, chunk_size: int = 500, overlap: int = 80) -> List[str]:
        """Разбивает текст на фрагменты с перекрытием по границам предложений."""
        chunks = []
        if not text:
            return chunks

        start = 0
        while start < len(text):
            end = min(start + chunk_size, len(text))
            if end < len(text):
                last_period = text.rfind(". ", start, end)
                if last_period != -1 and last_period > start + chunk_size // 2:
                    end = last_period + 1
            chunk = text[start:end].strip()
            if len(chunk) > 20:
                chunks.append(chunk)
            start = end - overlap
            if start >= len(text) - overlap:
                break
        return chunks

    def add_document(self, filename: str, file_path: str, file_type: str) -> Dict[str, Any]:
        """Индексирует документ и сохраняет его фрагменты в SQLite."""
        text = self.extract_text(file_path, file_type)
        chunks = self.chunk_text(text)
        file_size = os.path.getsize(file_path)

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("""
        INSERT INTO documents (filename, file_type, file_size, uploaded_at, total_chunks, status)
        VALUES (?, ?, ?, ?, ?, 'indexed')
        """, (filename, file_type, file_size, datetime.now().isoformat(), len(chunks)))
        doc_id = cursor.lastrowid

        for idx, chunk in enumerate(chunks):
            cursor.execute("""
            INSERT INTO document_chunks (document_id, chunk_index, content)
            VALUES (?, ?, ?)
            """, (doc_id, idx, chunk))

        conn.commit()
        conn.close()

        self._sync_vector_index()

        return {
            "id": doc_id,
            "filename": filename,
            "file_type": file_type,
            "file_size": file_size,
            "total_chunks": len(chunks),
            "status": "indexed"
        }

    def delete_document(self, doc_id: int):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
        cursor.execute("DELETE FROM document_chunks WHERE document_id = ?", (doc_id,))
        conn.commit()
        conn.close()
        self._sync_vector_index()

    def list_documents(self) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM documents ORDER BY uploaded_at DESC")
        rows = cursor.fetchall()
        conn.close()
        return [dict(r) for r in rows]

    def _sync_vector_index(self):
        """Строит TF-IDF матрицу по всем фрагментам документов из БД."""
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
        SELECT c.id, c.document_id, c.chunk_index, c.content, d.filename
        FROM document_chunks c
        JOIN documents d ON c.document_id = d.id
        """)
        self.chunk_cache = [dict(r) for r in cursor.fetchall()]
        conn.close()

        if self.chunk_cache:
            texts = [c["content"] for c in self.chunk_cache]
            self.tfidf_matrix = self.vectorizer.fit_transform(texts)
            self.fitted = True
        else:
            self.fitted = False

    def query(self, query_text: str, top_k: int = 3) -> List[Dict[str, Any]]:
        """Возвращает наиболее релевантные фрагменты по косинусному сходству."""
        if not self.fitted or not self.chunk_cache or not query_text.strip():
            return []

        try:
            q_vec = self.vectorizer.transform([query_text])
            similarities = cosine_similarity(q_vec, self.tfidf_matrix)[0]

            top_indices = np.argsort(similarities)[::-1][:top_k]
            results = []

            for idx in top_indices:
                score = float(similarities[idx])
                if score > 0.04:
                    item = dict(self.chunk_cache[idx])
                    item["similarity_score"] = round(score, 4)
                    results.append(item)
            return results
        except Exception as e:
            print(f"RAG search error: {e}")
            return []


rag_engine = RAGEngine()
