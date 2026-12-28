from typing import Optional, Literal, TypedDict, List
from pydantic import BaseModel, Field


class ExtractedDetail(BaseModel):
    intent: Literal["confirm", "cancel", "reschedule", "question", "urgent_escalate", "dnc", "unknown"] = Field(
        description="Customer intent inferred from the reply."
    )
    appliance_problem: Optional[str] = Field(
        default=None, description="Normalized appliance issue description in English."
    )
    landmark: Optional[str] = Field(
        default=None, description="Address landmark if mentioned."
    )
    time_slot: Optional[str] = Field(
        default=None,
        description="One of '09:00-11:00', '11:00-13:00', '14:00-16:00', '16:00-18:00', 'ambiguous', or null."
    )
    urgency: Literal["normal", "high", "critical"] = Field(
        default="normal", description="'critical' for burning smell, smoke, sparks, or shock risk."
    )
    language: Literal["en", "hi", "mixed"] = Field(default="en")
    confidence: Literal["high", "low"] = Field(default="high")


class CallState(TypedDict, total=False):
    visit_id: int
    customer_id: int
    customer_name: str
    phone: str
    appliance: str
    requested_slot: str
    landmark: str
    scheduled_date: str

    # Inputs for simulation
    dtmf_input: Optional[str]          # '1', '2', '3', '7', or None (no answer)
    customer_reply: Optional[str]      # Free text (Hindi / Hinglish / English)

    # Calling agent outputs
    call_outcome: str                  # confirmed, cancelled, reschedule_requested, invalid_key, no_answer
    calling_message: str

    # Detail agent outputs
    extracted_json: dict
    rag_answer: Optional[str]
    rag_found: bool

    # Decision agent outputs
    final_status: str                  # scheduled, cancelled, waitlist_backfill, needs_human, pending_retry, dnc_blocked
    assigned_technician: Optional[str]
    assigned_slot: Optional[str]
    backfilled_customer: Optional[str]
    decision_reason: str
    needs_human: bool
    transcript: List[dict]