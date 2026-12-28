import os
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from src.state import CallState, ExtractedDetail
from src.rag import faq_rag

SYSTEM_PROMPT = """You are a home appliance repair service detail-extraction agent.
Convert the customer's Hindi, Hinglish, or English reply into structured JSON.
Rules:
- If they mention burning smell, smoke, sparks, or shock: set intent='urgent_escalate' and urgency='critical'.
- If they say "do not call me again" or opt out: set intent='dnc'.
- If they change their mind and won't be home: set intent='cancel'.
- If the time is vague like "after lunch, maybe" or "sometime": set time_slot='ambiguous' and confidence='low'.
- Valid slots are '09:00-11:00', '11:00-13:00', '14:00-16:00', '16:00-18:00'.
"""

prompt = ChatPromptTemplate.from_messages([
    ("system", SYSTEM_PROMPT),
    ("human", "Appliance: {appliance}\nCustomer reply: {reply}"),
])


def _get_llm():
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key or api_key == "your_groq_api_key_here":
        return None
    return ChatGroq(model="openai/gpt-oss-120b", temperature=0).with_structured_output(ExtractedDetail)


def detail_agent_node(state: CallState) -> CallState:
    reply = (state.get("customer_reply") or "").strip()
    transcript = list(state.get("transcript", []))
    if reply:
        transcript.append({"role": "customer", "text": reply})

    rag_found = False
    rag_answer = None

    llm = _get_llm()
    if llm and reply:
        extracted: ExtractedDetail = (prompt | llm).invoke({
            "appliance": state["appliance"],
            "reply": reply,
        })
        data = extracted.model_dump()
    else:
        # Lightweight deterministic fallback if GROQ_API_KEY isn't set yet
        low = reply.lower()
        if "do not call" in low or "don't call" in low or "mat karo" in low:
            data = {"intent": "dnc", "appliance_problem": None, "landmark": state.get("landmark"), "time_slot": None, "urgency": "normal", "language": "en", "confidence": "high"}
        elif "burning" in low or "smoke" in low or "jala hua" in low or "spark" in low:
            data = {"intent": "urgent_escalate", "appliance_problem": "burning smell reported", "landmark": state.get("landmark"), "time_slot": None, "urgency": "critical", "language": "en", "confidence": "high"}
        elif "not be home" in low or "cancel" in low or "nahi rahunga" in low:
            data = {"intent": "cancel", "appliance_problem": None, "landmark": state.get("landmark"), "time_slot": None, "urgency": "normal", "language": "en", "confidence": "high"}
        elif "after lunch" in low or "maybe" in low or "kabhi" in low:
            data = {"intent": "reschedule", "appliance_problem": None, "landmark": state.get("landmark"), "time_slot": "ambiguous", "urgency": "normal", "language": "en", "confidence": "low"}
        elif "?" in reply or "cost" in low or "price" in low or "warranty" in low:
            data = {"intent": "question", "appliance_problem": None, "landmark": state.get("landmark"), "time_slot": None, "urgency": "normal", "language": "en", "confidence": "high"}
        else:
            data = {"intent": "confirm", "appliance_problem": reply or "general check", "landmark": state.get("landmark"), "time_slot": state.get("requested_slot"), "urgency": "normal", "language": "en", "confidence": "high"}

    if data["intent"] == "question":
        rag_found, rag_answer, _ = faq_rag.query(reply)
        transcript.append({"role": "agent", "text": rag_answer})
    elif data["intent"] == "urgent_escalate":
        transcript.append({"role": "agent", "text": "SAFETY ALERT: Please switch off and unplug the appliance immediately. Connecting you to our safety team."})
    elif data["intent"] == "dnc":
        transcript.append({"role": "agent", "text": "Understood. We have added you to our Do-Not-Call list and will not call again."})

    return {
        **state,
        "extracted_json": data,
        "rag_found": rag_found,
        "rag_answer": rag_answer,
        "transcript": transcript,
    }