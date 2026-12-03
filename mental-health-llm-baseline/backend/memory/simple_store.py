"""
Simple session storage for baseline system
Stores only conversation message history
"""
from typing import Dict, List


class SimpleSessionStore:
    """
    Minimal session storage - conversation history only
    No complex state, no attribution analysis, no therapy planning
    """

    def __init__(self):
        self._sessions: Dict[str, List[dict]] = {}

    def get(self, session_id: str) -> List[dict]:
        """
        Get conversation history for session

        Args:
            session_id: Session identifier

        Returns:
            List of {role, content} message dicts
        """
        if session_id not in self._sessions:
            self._sessions[session_id] = []
        return self._sessions[session_id]

    def add_message(self, session_id: str, role: str, content: str):
        """
        Add message to session history

        Args:
            session_id: Session identifier
            role: "user" or "assistant"
            content: Message text
        """
        messages = self.get(session_id)
        messages.append({"role": role, "content": content})

    def clear(self, session_id: str):
        """
        Clear session history

        Args:
            session_id: Session identifier
        """
        if session_id in self._sessions:
            del self._sessions[session_id]


# Global instance
simple_store = SimpleSessionStore()
