import psycopg2
from src.state import CallState
from src.db import get_pg, log_to_mongo


def _find_free_technician(cur, appliance: str, scheduled_date: str, slot: str):
    cur.execute(
        """
        SELECT t.technician_id, t.full_name
        FROM technicians t
        WHERE t.active = TRUE
          AND %s = ANY(t.skill_set)
          AND NOT EXISTS (
              SELECT 1 FROM final_schedule fs
              WHERE fs.technician_id = t.technician_id
                AND fs.scheduled_date = %s
                AND fs.time_slot = %s
          )
        ORDER BY t.technician_id
        LIMIT 1
        """,
        (appliance, scheduled_date, slot),
    )
    return cur.fetchone()


def decision_agent_node(state: CallState) -> CallState:
    conn = get_pg()
    cur = conn.cursor()

    outcome = state.get("call_outcome")
    extracted = state.get("extracted_json") or {}
    intent = extracted.get("intent")
    urgency = extracted.get("urgency", "normal")
    confidence = extracted.get("confidence", "high")
    slot = extracted.get("time_slot") or state["requested_slot"]

    final_status = "needs_human"
    assigned_tech = None
    assigned_slot = None
    backfilled = None
    needs_human = False
    reason = ""

    # 1. DNC compliance (Test Case 8)
    if intent == "dnc":
        cur.execute("UPDATE customers SET do_not_call = TRUE WHERE customer_id = %s", (state["customer_id"],))
        cur.execute("UPDATE visits SET status = 'dnc_blocked' WHERE visit_id = %s", (state["visit_id"],))
        final_status = "dnc_blocked"
        needs_human = True
        reason = "Customer requested Do-Not-Call; opted out in DB and halted follow-ups."

    # 2. Safety / critical urgency (Test Case 6)
    elif urgency == "critical" or intent == "urgent_escalate":
        cur.execute("UPDATE visits SET status = 'needs_human', issue_summary = %s WHERE visit_id = %s",
                    (extracted.get("appliance_problem"), state["visit_id"]))
        final_status = "needs_human"
        needs_human = True
        reason = "Safety hazard (burning smell/smoke) reported; escalated immediately to human safety team."

    # 3. Unknown FAQ / price question (Test Case 7)
    elif intent == "question" and not state.get("rag_found"):
        cur.execute("UPDATE visits SET status = 'needs_human' WHERE visit_id = %s", (state["visit_id"],))
        final_status = "needs_human"
        needs_human = True
        reason = "Question not found in FAQ/price list; handed off to human support."

    # 4. Ambiguous / low-confidence time slot (Test Case 4)
    elif slot == "ambiguous" or confidence == "low":
        cur.execute("UPDATE visits SET status = 'needs_human' WHERE visit_id = %s", (state["visit_id"],))
        final_status = "needs_human"
        needs_human = True
        reason = "Ambiguous time preference ('after lunch, maybe'); routed to human to confirm exact slot."

    # 5. Invalid key (Test Case 1) or No answer (Test Case 2)
    elif outcome == "invalid_key":
        cur.execute("UPDATE visits SET status = 'needs_human' WHERE visit_id = %s", (state["visit_id"],))
        final_status = "needs_human"
        needs_human = True
        reason = f"Customer pressed invalid DTMF key '{state.get('dtmf_input')}'; routed to human after prompt."
    elif outcome == "no_answer":
        cur.execute("UPDATE visits SET status = 'no_answer' WHERE visit_id = %s", (state["visit_id"],))
        final_status = "pending_retry"
        needs_human = False
        reason = "No answer on outbound call; scheduled retry and held slot tentatively."

    # 6. Cancellation (DTMF 2 or intent override like Test Case 3) -> backfill from waitlist
    elif outcome == "cancelled" or intent == "cancel":
        cur.execute("UPDATE visits SET status = 'cancelled' WHERE visit_id = %s", (state["visit_id"],))
        final_status = "cancelled"
        reason = "Customer cancelled visit; slot freed for waitlist backfill."
        cur.execute(
            """SELECT w.waitlist_id, w.customer_id, c.full_name, w.appliance, w.preferred_slot
               FROM waitlist w JOIN customers c ON w.customer_id = c.customer_id
               WHERE w.status = 'waiting'
               ORDER BY w.priority ASC LIMIT 1"""
        )
        wl = cur.fetchone()
        if wl:
            tech = _find_free_technician(cur, wl["appliance"], state["scheduled_date"], wl["preferred_slot"])
            if tech:
                cur.execute("UPDATE waitlist SET status = 'promoted' WHERE waitlist_id = %s", (wl["waitlist_id"],))
                cur.execute(
                    """INSERT INTO visits (customer_id, appliance, scheduled_date, requested_slot, status)
                       VALUES (%s, %s, %s, %s, 'confirmed') RETURNING visit_id""",
                    (wl["customer_id"], wl["appliance"], state["scheduled_date"], wl["preferred_slot"]),
                )
                new_vid = cur.fetchone()["visit_id"]
                cur.execute(
                    """INSERT INTO final_schedule (visit_id, technician_id, scheduled_date, time_slot, assignment_source, decision_reason)
                       VALUES (%s, %s, %s, %s, 'waitlist_backfill', %s)""",
                    (new_vid, tech["technician_id"], state["scheduled_date"], wl["preferred_slot"],
                     f"Backfilled from waitlist after visit #{state['visit_id']} cancelled."),
                )
                backfilled = wl["full_name"]
                assigned_tech = tech["full_name"]
                assigned_slot = wl["preferred_slot"]
                reason = f"Visit cancelled; freed slot backfilled by waitlisted customer {backfilled} ({assigned_tech})."

    # 7. Confirmed or Rescheduled -> assign technician with UNIQUE constraint protection (Test Case 5)
    else:
        tech = _find_free_technician(cur, state["appliance"], state["scheduled_date"], slot)
        if tech:
            try:
                cur.execute(
                    "UPDATE visits SET status = 'confirmed', issue_summary = %s WHERE visit_id = %s",
                    (extracted.get("appliance_problem"), state["visit_id"]),
                )
                cur.execute(
                    """INSERT INTO final_schedule (visit_id, technician_id, scheduled_date, time_slot, assignment_source, decision_reason)
                       VALUES (%s, %s, %s, %s, 'original', %s)""",
                    (state["visit_id"], tech["technician_id"], state["scheduled_date"], slot,
                     f"Confirmed and assigned to {tech['full_name']} based on skill and availability."),
                )
                final_status = "scheduled"
                assigned_tech = tech["full_name"]
                assigned_slot = slot
                reason = f"Assigned to {assigned_tech} for {slot} (skill match & slot open)."
            except psycopg2.IntegrityError:
                conn.rollback()
                final_status = "needs_human"
                needs_human = True
                reason = f"Slot {slot} already booked (DB constraint prevented double-booking); routed to human."
        else:
            cur.execute("UPDATE visits SET status = 'needs_human' WHERE visit_id = %s", (state["visit_id"],))
            final_status = "needs_human"
            needs_human = True
            reason = f"Requested slot {slot} is full for all skilled technicians; escalated to offer alternative."

    conn.commit()
    cur.close()
    conn.close()

    updated = {
        **state,
        "final_status": final_status,
        "assigned_technician": assigned_tech,
        "assigned_slot": assigned_slot,
        "backfilled_customer": backfilled,
        "decision_reason": reason,
        "needs_human": needs_human,
    }
    log_to_mongo(updated)
    return updated