from langgraph.graph import StateGraph, END
from src.state import CallState
from src.agents.calling_agent import calling_agent_node
from src.agents.detail_agent import detail_agent_node
from src.agents.decision_agent import decision_agent_node


def route_after_calling(state: CallState) -> str:
    if state.get("call_outcome") in ("confirmed", "reschedule_requested"):
        return "detail_agent"
    return "decision_agent"


def build_graph():
    graph = StateGraph(CallState)
    graph.add_node("calling_agent", calling_agent_node)
    graph.add_node("detail_agent", detail_agent_node)
    graph.add_node("decision_agent", decision_agent_node)

    graph.set_entry_point("calling_agent")
    graph.add_conditional_edges(
        "calling_agent",
        route_after_calling,
        {"detail_agent": "detail_agent", "decision_agent": "decision_agent"},
    )
    graph.add_edge("detail_agent", "decision_agent")
    graph.add_edge("decision_agent", END)
    return graph.compile()