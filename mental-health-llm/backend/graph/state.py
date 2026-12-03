from typing import TypedDict, Optional
from typing_extensions import Annotated
from langgraph.graph import add_messages

class ConversationState(TypedDict):
    messages: Annotated[list, add_messages]
    current_analysis: Optional[dict]
    current_plan: Optional[dict]
    current_feedback: Optional[str]
    risk_level: Optional[str]
    analysis_turn: int
    therapy_turn: int
    session_id: str
    current_therapy_stage: Optional[int]  # 1, 2, 3, or 4 for therapy stage tracking
    stage_history: list  # [(therapy_turn, stage, stage_name), ...]


