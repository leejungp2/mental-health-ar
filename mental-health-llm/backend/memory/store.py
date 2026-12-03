from typing import Dict
from backend.graph.state import ConversationState

class SessionStore:
    def __init__(self):
        self._sessions: Dict[str, ConversationState] = {}

    def get(self, session_id: str) -> ConversationState:

        if session_id not in self._sessions:

            self._sessions[session_id] = {
                "messages": [],
                "current_analysis": None,
                "current_plan": None,
                "current_feedback": None,
                "risk_level": None,
                "analysis_turn": 0,
                "therapy_turn": 0,
                "session_id": session_id,
                "current_therapy_stage": None,
                "stage_history": []
            }
        return self._sessions[session_id]
    
    def update(self, session_id: str, state: ConversationState):
        self._sessions[session_id] = state
    
    def delete(self, session_id: str):
        if session_id in self._sessions:
            del self._sessions[session_id]            

session_store = SessionStore()