import os
import json
import shutil
import time
from typing import Optional, List, Dict, Any

class MultimodalStorage:
    def __init__(self, base_dir: Optional[str] = None):
        self.base_dir = base_dir or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "multimodal_data")
        os.makedirs(self.base_dir, exist_ok=True)
        self.sessions_path = os.path.join(self.base_dir, "sessions.json")
        self._ensure_sessions_file()

    def _ensure_sessions_file(self):
        if not os.path.exists(self.sessions_path):
            with open(self.sessions_path, "w", encoding="utf-8") as f:
                json.dump({"chats": []}, f, ensure_ascii=False, indent=2)

    def _read_data(self) -> Dict[str, Any]:
        try:
            with open(self.sessions_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {"chats": []}

    def _write_data(self, data: Dict[str, Any]):
        temp_path = self.sessions_path + ".tmp"
        with open(temp_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(temp_path, self.sessions_path)

    def list_chats(self) -> List[Dict[str, Any]]:
        data = self._read_data()
        chats = data.get("chats", [])
        summaries = []
        for c in chats:
            last_image = None
            for m in reversed(c.get("messages", [])):
                if m.get("annotated_image_url"):
                    last_image = m.get("annotated_image_url")
                    break
            summaries.append({
                "id": c["id"],
                "title": c.get("title", "Новый анализ"),
                "created_at": c.get("created_at"),
                "updated_at": c.get("updated_at", c.get("created_at")),
                "message_count": len(c.get("messages", [])),
                "last_image": last_image,
                "mode": c.get("mode", "detect")
            })
        summaries.sort(key=lambda x: x.get("updated_at", ""), reverse=True)
        return summaries

    def get_chat(self, chat_id: str) -> Optional[Dict[str, Any]]:
        data = self._read_data()
        for c in data.get("chats", []):
            if c["id"] == chat_id:
                return c
        return None

    def create_chat(self, title: Optional[str] = None, mode: str = "detect") -> Dict[str, Any]:
        data = self._read_data()
        timestamp_str = time.strftime("%Y-%m-%d %H:%M")
        chat_num = len(data.get("chats", [])) + 1
        chat_id = f"mm_chat_{int(time.time() * 1000)}"
        chat_title = title.strip() if title and title.strip() else f"Анализ #{chat_num} ({timestamp_str})"

        new_chat = {
            "id": chat_id,
            "title": chat_title,
            "mode": mode,
            "created_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "updated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "messages": []
        }

        chat_media_dir = os.path.join(self.base_dir, chat_id)
        os.makedirs(chat_media_dir, exist_ok=True)

        data.setdefault("chats", []).append(new_chat)
        self._write_data(data)
        return new_chat

    def rename_chat(self, chat_id: str, new_title: str) -> Optional[Dict[str, Any]]:
        data = self._read_data()
        for c in data.get("chats", []):
            if c["id"] == chat_id:
                c["title"] = new_title.strip() or c["title"]
                c["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
                self._write_data(data)
                return c
        return None

    def delete_chat(self, chat_id: str) -> bool:
        data = self._read_data()
        chats = data.get("chats", [])
        initial_len = len(chats)
        data["chats"] = [c for c in chats if c["id"] != chat_id]
        if len(data["chats"]) < initial_len:
            self._write_data(data)
            media_dir = os.path.join(self.base_dir, chat_id)
            if os.path.isdir(media_dir):
                shutil.rmtree(media_dir, ignore_errors=True)
            return True
        return False

    def add_message(self, chat_id: str, message: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        data = self._read_data()
        for c in data.get("chats", []):
            if c["id"] == chat_id:
                if "id" not in message:
                    message["id"] = f"msg_{int(time.time() * 1000)}"
                if "timestamp" not in message:
                    message["timestamp"] = time.strftime("%Y-%m-%dT%H:%M:%S")
                c.setdefault("messages", []).append(message)
                c["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
                self._write_data(data)
                return message
        return None

    def save_media(self, chat_id: str, filename: str, content: bytes) -> str:
        safe_name = os.path.basename(filename)
        chat_dir = os.path.join(self.base_dir, chat_id)
        os.makedirs(chat_dir, exist_ok=True)
        target_path = os.path.join(chat_dir, safe_name)
        with open(target_path, "wb") as f:
            f.write(content)
        return safe_name

    def get_media_path(self, chat_id: str, filename: str) -> Optional[str]:
        safe_name = os.path.basename(filename)
        candidate = os.path.join(self.base_dir, chat_id, safe_name)
        abs_candidate = os.path.abspath(candidate)
        abs_base = os.path.abspath(self.base_dir)
        if abs_candidate.startswith(abs_base) and os.path.isfile(abs_candidate):
            return abs_candidate
        return None
