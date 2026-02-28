"""Session storage backends for BSML.

Provides session management with configurable storage backends.
"""

from __future__ import annotations

import time
import uuid
from abc import ABC, abstractmethod
from typing import Any

from bsml.runtime.cf_struct import CFStruct


class SessionStore(ABC):
    """Abstract base class for session storage."""

    @abstractmethod
    def get(self, session_id: str) -> CFStruct | None:
        """Retrieve a session by ID. Returns None if not found or expired."""
        ...

    @abstractmethod
    def set(self, session_id: str, data: CFStruct) -> None:
        """Store session data."""
        ...

    @abstractmethod
    def delete(self, session_id: str) -> None:
        """Delete a session."""
        ...

    @abstractmethod
    def create(self) -> str:
        """Create a new session and return its ID."""
        ...


class MemorySessionStore(SessionStore):
    """In-memory session store (suitable for development)."""

    def __init__(self, timeout_seconds: int = 1800):
        self._sessions: dict[str, tuple[CFStruct, float]] = {}
        self._timeout: int = timeout_seconds

    def get(self, session_id: str) -> CFStruct | None:
        if session_id not in self._sessions:
            return None
        data, last_access = self._sessions[session_id]
        if time.time() - last_access > self._timeout:
            del self._sessions[session_id]
            return None
        self._sessions[session_id] = (data, time.time())
        return data

    def set(self, session_id: str, data: CFStruct) -> None:
        self._sessions[session_id] = (data, time.time())

    def delete(self, session_id: str) -> None:
        self._sessions.pop(session_id, None)

    def create(self) -> str:
        session_id: str = str(uuid.uuid4()).upper()
        self._sessions[session_id] = (CFStruct(), time.time())
        return session_id

    def cleanup_expired(self) -> int:
        """Remove expired sessions. Returns count of removed sessions."""
        now: float = time.time()
        expired: list[str] = [
            sid for sid, (_, ts) in self._sessions.items()
            if now - ts > self._timeout
        ]
        for sid in expired:
            del self._sessions[sid]
        return len(expired)
