from langgraph.graph import StateGraph, END
from backend.graph.state import ConversationState
from backend.graph.nodes import safety_check_node, analyze_node, plan_node, respond_therapy_node, feedback_node

def route_after_safety(state: ConversationState) -> str:
    if state.get("risk_level") == "high":
        return END
    has_plan = bool(state.get("current_plan"))
    return "respond_therapy" if has_plan else "analyze"

def route_after_analyze(state: ConversationState) -> str:
    analysis = state.get("current_analysis")
    is_complete = analysis.get("is_complete") if analysis else False

    if analysis and is_complete:
        return "plan"
    else:
        return END

def route_after_respond(state: ConversationState) -> str:
    therapy_turn = state.get("therapy_turn", 0)

    if therapy_turn > 0 and therapy_turn % 5 == 0:
        return "feedback"
    return END

def create_workflow() -> StateGraph:
    workflow = StateGraph(ConversationState)

    workflow.add_node("safety_check", safety_check_node)
    workflow.add_node("analyze", analyze_node)
    workflow.add_node("plan", plan_node)
    workflow.add_node("feedback", feedback_node)
    workflow.add_node("respond_therapy", respond_therapy_node)

    workflow.set_entry_point("safety_check")

    workflow.add_conditional_edges(
        "safety_check",
        route_after_safety,
        {
            "analyze": "analyze",
            "respond_therapy": "respond_therapy",
            END: END
        }
    )

    workflow.add_conditional_edges(
        "analyze",
        route_after_analyze,
        {
            "plan": "plan",
            END: END
        }
    )

    workflow.add_edge("plan", "respond_therapy")
    
    workflow.add_conditional_edges(
        "respond_therapy",
        route_after_respond,
        {
            "feedback": "feedback",
            END: END
        }
    )
    
    workflow.add_edge("feedback", END)

    return workflow

app = create_workflow().compile()