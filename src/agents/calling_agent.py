from src.state import CallState
from src.db import get_pg

IVR_PROMPT = "Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule."


def calling_agent_node(state: CallState) -> CallState:
    dtmf = state.get("dtmf_input")
    transcript = list(state.get("transcript", []))
    transcript.append({"role": "agent", "text": IVR_PROMPT})

    if dtmf is None or str(dtmf).strip() == "":
        outcome = "no_answer"
        msg = "No answer received. Logged for retry."
    elif dtmf == "1":
        outcome = "confirmed"
        msg = "Thanks for confirming! Please tell us the appliance issue, landmark, and preferred slot."
    elif dtmf == "2":
        outcome = "cancelled"
        msg = "Got it, your visit is cancelled. Your slot will be offered to a waitlisted customer."
    elif dtmf == "3":
        outcome = "reschedule_requested"
        msg = "Sure, let's reschedule. Please share your preferred slot, issue, and landmark."
    else:
        outcome = "invalid_key"
        msg = f"Invalid key '{dtmf}'. Please press 1 to confirm, 2 to cancel, or 3 to reschedule. Escalating if unresolved."

    transcript.append({"role": "customer", "dtmf": dtmf})
    transcript.append({"role": "agent", "text": msg})

    # Save every response to PostgreSQL
    conn = get_pg()
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO call_responses (visit_id, customer_id, dtmf_input, outcome, raw_reply)
           VALUES (%s, %s, %s, %s, %s)""",
        (state["visit_id"], state["customer_id"], dtmf, outcome, state.get("customer_reply")),
    )
    conn.commit()
    cur.close()
    conn.close()

    return {
        **state,
        "call_outcome": outcome,
        "calling_message": msg,
        "transcript": transcript,
    }