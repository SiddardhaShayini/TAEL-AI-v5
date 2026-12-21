"""Three-Tier Memory System & User Privacy Controls (TAEL_Vision_Plan.md §15)."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import re
from typing import Any, Dict, List, Optional
import uuid

from database.db_manager import DatabaseManager

SETTING_REMEMBER_CHATS = "memory.remember_chats"
SETTING_REMEMBER_PERSONAL = "memory.remember_personal_info"
SETTING_REMEMBER_LONG_TERM = "memory.remember_long_term"

_PERSONAL_PATTERNS = (
    re.compile(r"\bmy name is\s+([A-Za-z][A-Za-z\s'-]{1,40})", re.IGNORECASE),
    re.compile(r"\bcall me\s+([A-Za-z][A-Za-z\s'-]{1,30})", re.IGNORECASE),
    re.compile(r"\bi live in\s+([A-Za-z0-9,\s'-]{2,60})", re.IGNORECASE),
    re.compile(r"\bi work (?:as|at|in)\s+([A-Za-z0-9,\s'-]{2,60})", re.IGNORECASE),
)

_LONG_TERM_PATTERNS = (
    re.compile(r"\bremember that\s+(.{4,160})", re.IGNORECASE),
    re.compile(r"\bi prefer\s+(.{3,120})", re.IGNORECASE),
    re.compile(r"\balways use\s+(.{3,120})", re.IGNORECASE),
    re.compile(r"\bmy favorite\s+(.{3,120})", re.IGNORECASE),
)


def _str_to_bool(value: Optional[str], default: bool) -> bool:
    if value is None:
        return default
    return value.strip().lower() in ("1", "true", "yes", "on")


@dataclass
class MemorySettings:
    """Three independent user-controlled memory privacy switches."""

    remember_chats: bool = True
    remember_personal_info: bool = False
    remember_long_term: bool = False

    def to_dict(self) -> Dict[str, bool]:
        return asdict(self)


class ShortTermBuffer:
    """Tier 1: RAM-only working context buffer for active conversations."""

    def __init__(self, max_turns_per_session: int = 30) -> None:
        self._max_turns = max_turns_per_session
        self._sessions: Dict[str, List[Dict[str, str]]] = {}

    def append(self, session_id: str, role: str, content: str) -> None:
        turns = self._sessions.setdefault(session_id, [])
        turns.append({"role": role, "content": content})
        if len(turns) > self._max_turns:
            del turns[: len(turns) - self._max_turns]

    def get(self, session_id: str) -> List[Dict[str, str]]:
        return list(self._sessions.get(session_id, []))

    def clear_session(self, session_id: str) -> None:
        self._sessions.pop(session_id, None)

    def clear_all(self) -> None:
        self._sessions.clear()


class MemoryManager:
    """Coordinates Short-Term, Conversation, and Long-Term/Personal memories with strict switch gating."""

    def __init__(
        self,
        db: DatabaseManager,
        app_config: Optional[Dict[str, Any]] = None,
        *,
        user_id: str = "default",
    ) -> None:
        self.db = db
        self.config = app_config or {}
        self.user_id = user_id
        self.short_term = ShortTermBuffer()
        self._ephemeral_sessions: Dict[str, Dict[str, Any]] = {}

        self.db.users.ensure_default_user(user_id=self.user_id)
        self._ensure_default_settings()

    def _ensure_default_settings(self) -> None:
        mem_cfg = self.config.get("memory", {})
        defaults = {
            SETTING_REMEMBER_CHATS: str(bool(mem_cfg.get("remember_chats", True))).lower(),
            SETTING_REMEMBER_PERSONAL: str(bool(mem_cfg.get("remember_personal_info", False))).lower(),
            SETTING_REMEMBER_LONG_TERM: str(bool(mem_cfg.get("remember_long_term", False))).lower(),
        }
        for key, val in defaults.items():
            if self.db.settings.get(key) is None:
                self.db.settings.set(key, val)

    def get_settings(self) -> MemorySettings:
        mem_cfg = self.config.get("memory", {})
        return MemorySettings(
            remember_chats=_str_to_bool(
                self.db.settings.get_value(SETTING_REMEMBER_CHATS),
                bool(mem_cfg.get("remember_chats", True)),
            ),
            remember_personal_info=_str_to_bool(
                self.db.settings.get_value(SETTING_REMEMBER_PERSONAL),
                bool(mem_cfg.get("remember_personal_info", False)),
            ),
            remember_long_term=_str_to_bool(
                self.db.settings.get_value(SETTING_REMEMBER_LONG_TERM),
                bool(mem_cfg.get("remember_long_term", False)),
            ),
        )

    def update_settings(
        self,
        *,
        remember_chats: Optional[bool] = None,
        remember_personal_info: Optional[bool] = None,
        remember_long_term: Optional[bool] = None,
    ) -> MemorySettings:
        if remember_chats is not None:
            self.db.settings.set(SETTING_REMEMBER_CHATS, str(bool(remember_chats)).lower())
        if remember_personal_info is not None:
            self.db.settings.set(SETTING_REMEMBER_PERSONAL, str(bool(remember_personal_info)).lower())
        if remember_long_term is not None:
            self.db.settings.set(SETTING_REMEMBER_LONG_TERM, str(bool(remember_long_term)).lower())
        return self.get_settings()

    # ------------------------------------------------------------------
    # Tier 2: Conversation Memory (gated by Remember Chats)
    # ------------------------------------------------------------------

    def create_session(
        self,
        title: str = "New Chat",
        *,
        model_id: Optional[str] = None,
        session_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        settings = self.get_settings()
        if not settings.remember_chats:
            sid = session_id or str(uuid.uuid4())
            session = {
                "id": sid,
                "user_id": self.user_id,
                "title": title,
                "model_id": model_id,
                "ephemeral": True,
            }
            self._ephemeral_sessions[sid] = session
            return dict(session)

        row = self.db.sessions.create(
            self.user_id, title, model_id=model_id, session_id=session_id
        )
        row["ephemeral"] = False
        return row

    def add_message(
        self,
        session_id: str,
        role: str,
        content: str,
        *,
        enhanced_prompt: Optional[str] = None,
        token_count: int = 0,
    ) -> Dict[str, Any]:
        # Always keep short-term RAM working buffer updated for the active session.
        self.short_term.append(session_id, role, content)

        settings = self.get_settings()
        is_ephemeral = session_id in self._ephemeral_sessions
        if not settings.remember_chats or is_ephemeral:
            return {
                "id": str(uuid.uuid4()),
                "session_id": session_id,
                "role": role,
                "content": content,
                "enhanced_prompt": enhanced_prompt,
                "token_count": token_count,
                "ephemeral": True,
            }

        row = self.db.messages.create(
            session_id,
            role,
            content,
            enhanced_prompt=enhanced_prompt,
            token_count=token_count,
        )
        row["ephemeral"] = False
        return row

    def get_conversation_history(self, session_id: str, limit: int = 50) -> List[Dict[str, str]]:
        ram_turns = self.short_term.get(session_id)
        if ram_turns:
            return ram_turns[-limit:]

        settings = self.get_settings()
        if not settings.remember_chats or session_id in self._ephemeral_sessions:
            return []

        rows = self.db.messages.list_by_session(session_id, limit=limit)
        return [{"role": r["role"], "content": r["content"]} for r in rows]

    def list_sessions(self, limit: int = 100) -> List[Dict[str, Any]]:
        """List active sessions; hides persisted DB chats when Remember Chats is OFF."""
        settings = self.get_settings()
        if not settings.remember_chats:
            return [dict(s) for s in self._ephemeral_sessions.values()]
        return self.db.sessions.list_by_user(self.user_id, limit=limit)

    def delete_session(self, session_id: str) -> bool:
        """Delete a session from RAM buffers, ephemeral store, and SQLite."""
        self.short_term.clear_session(session_id)
        ephemeral_removed = self._ephemeral_sessions.pop(session_id, None) is not None
        db_removed = self.db.sessions.delete(session_id)
        return ephemeral_removed or db_removed

    # ------------------------------------------------------------------
    # Tier 3: Personal & Long-Term Memory (strictly gated)
    # ------------------------------------------------------------------

    def is_category_allowed(self, category: str) -> bool:
        settings = self.get_settings()
        if category == "personal":
            return settings.remember_personal_info
        if category in ("long_term", "preference"):
            return settings.remember_long_term
        return False

    def save_memory(
        self,
        category: str,
        content: str,
        *,
        source_session_id: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """Persist a memory ONLY if its corresponding privacy switch is ON."""
        cleaned = content.strip()
        if not cleaned:
            return None
        if not self.is_category_allowed(category):
            return None

        # Avoid exact duplicates
        existing = self.db.memories.list_by_user(self.user_id, category=category)
        lowered = cleaned.lower()
        for item in existing:
            if item["content"].strip().lower() == lowered:
                return item

        return self.db.memories.create(
            self.user_id,
            category,
            cleaned,
            source_session_id=source_session_id,
        )

    def extract_and_store_from_message(
        self,
        user_message: str,
        *,
        session_id: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Extract candidate personal/long-term facts and store only if switches are ON."""
        text = " ".join(user_message.strip().split())
        if not text:
            return []

        stored: List[Dict[str, Any]] = []
        settings = self.get_settings()

        if settings.remember_personal_info:
            for pattern in _PERSONAL_PATTERNS:
                match = pattern.search(text)
                if match:
                    fact = match.group(0).strip().rstrip(".")
                    saved = self.save_memory("personal", fact, source_session_id=session_id)
                    if saved is not None:
                        stored.append(saved)

        if settings.remember_long_term:
            for pattern in _LONG_TERM_PATTERNS:
                match = pattern.search(text)
                if match:
                    fact = match.group(0).strip().rstrip(".")
                    cat = "preference" if "prefer" in fact.lower() or "favorite" in fact.lower() else "long_term"
                    saved = self.save_memory(cat, fact, source_session_id=session_id)
                    if saved is not None:
                        stored.append(saved)

        return stored

    def retrieve_relevant_memories(self, query: str, *, max_items: int = 6) -> List[str]:
        """Retrieve bounded memories for ContextBuilder, respecting active privacy switches."""
        settings = self.get_settings()
        candidates: List[Dict[str, Any]] = []
        if settings.remember_personal_info:
            candidates.extend(self.db.memories.list_by_user(self.user_id, category="personal"))
        if settings.remember_long_term:
            candidates.extend(self.db.memories.list_by_user(self.user_id, category="long_term"))
            candidates.extend(self.db.memories.list_by_user(self.user_id, category="preference"))

        if not candidates:
            return []

        query_words = {w for w in re.findall(r"[a-z0-9]+", query.lower()) if len(w) > 2}

        def _score(item: Dict[str, Any]) -> tuple[int, str]:
            words = set(re.findall(r"[a-z0-9]+", item["content"].lower()))
            overlap = len(query_words & words)
            return (overlap, str(item.get("updated_at", "")))

        ranked = sorted(candidates, key=_score, reverse=True)
        return [item["content"] for item in ranked[:max_items]]

    # ------------------------------------------------------------------
    # User Control CRUD (always available to view, edit, or delete)
    # ------------------------------------------------------------------

    def list_memories(self, category: Optional[str] = None) -> List[Dict[str, Any]]:
        return self.db.memories.list_by_user(self.user_id, category=category)

    def update_memory(
        self, memory_id: str, content: str, category: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        return self.db.memories.update(memory_id, content.strip(), category=category)

    def delete_memory(self, memory_id: str) -> bool:
        return self.db.memories.delete(memory_id)

    def close_session_cleanup(self) -> None:
        """Discard all RAM-only working buffers and ephemeral sessions on exit."""
        self.short_term.clear_all()
        self._ephemeral_sessions.clear()
