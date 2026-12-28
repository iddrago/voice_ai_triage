```text
# Voice AI Repair Triage Agent (LangGraph + RAG + Postgres + MongoDB)

An AI agent system that simulates outbound confirmation calls for a home appliance repair service, collects Hindi/Hinglish/English details into structured JSON, answers FAQ/price questions with RAG, and builds tomorrow's double-booking-safe technician schedule.

## Stack
- Orchestration: LangGraph (StateGraph with conditional routing)
- LLM & Structured Output: LangChain + Groq (openai/gpt-oss-120b) + Pydantic v2
- RAG: Local TF-IDF cosine similarity over data/faq_pricing.md with strict fallback threshold
- Observability: LangSmith (aws.api.smith.langchain.com)
- Databases: PostgreSQL 16 (transactional) + MongoDB 7 (transcripts & decision logs)

## Why PostgreSQL vs. MongoDB?
| Database | Data Stored | Why It Belongs Here |
| :--- | :--- | :--- |
| PostgreSQL | customers, technicians, visits, waitlist, call_responses, final_schedule | Strictly relational, transactional data requiring foreign keys, joins, and ACID guarantees. The UNIQUE (technician_id, scheduled_date, time_slot) constraint prevents double-booking at the database level. |
| MongoDB | agent_decision_logs (raw transcripts, extracted JSON, RAG metadata, decision reasons) | Flexible, semi-structured documents where conversation length, extracted appliance fields, and reasoning metadata vary per call. Ideal for fast writes and querying {"needs_human": true}. |

## Setup & Run
1. Start Docker containers:
   docker compose up -d
2. Create a virtual environment and install dependencies:
   python3 -m venv .venv && source .venv/bin/activate
   pip install -r requirements.txt
3. Configure .env with:
   GROQ_API_KEY, LANGCHAIN_TRACING_V2=true, LANGCHAIN_ENDPOINT=https://aws.api.smith.langchain.com, LANGCHAIN_API_KEY, LANGCHAIN_PROJECT=shramii-voice-ai-triage
4. Run the full simulation (8 test cases + normal flows + waitlist backfill):
   python -m src.run_demo

## Demo SQL & MongoDB Queries
- PostgreSQL: See db/queries.sql — lists tomorrow's confirmed and backfilled schedule ordered by technician and time slot.
- MongoDB:
  db.agent_decision_logs.find({ needs_human: true }, { _id: 0, visit_id: 1, customer_name: 1, decision_reason: 1 })

## Test Case Results (Verified)
| Case | Scenario | Outcome | Needs Human | Reason |
| :--- | :--- | :--- | :--- | :--- |
| TC1 | Presses 7 | needs_human | Yes | Invalid DTMF key logged and routed to human. |
| TC2 | Does not answer | pending_retry | No | Logged for retry; slot held tentatively. |
| TC3 | Presses 1, then "Actually, I will not be home" | cancelled | No | Intent override detected; freed slot backfilled by waitlisted customer Kavita Desai (Ravi Sharma). |
| TC4 | "Come sometime after lunch, maybe" | needs_human | Yes | Ambiguous time flagged (low confidence); routed to human. |
| TC5 | Requests 09:00-11:00 (already full) | needs_human | Yes | Slot full for all skilled technicians; escalated to offer alternative. |
| TC6 | "Geyser se burning smell aa raha hai!" | needs_human | Yes | Safety override triggered; immediate human safety escalation. |
| TC7 | "How much will the repair cost?" | needs_human | Yes | Not in FAQ; agent declines to guess and hands off to human. |
| TC8 | "Do not call me again" | dnc_blocked | Yes | do_not_call = TRUE set in Postgres; follow-ups halted. |

## Fine-Tuning Data & Docs
- data/finetune_samples.jsonl — 10 Hindi/Hinglish/English -> JSON training examples.
- docs/flow_diagram.md — LangGraph flow diagram.
- docs/integration_design.md — 1-page platform integration design.

## Demo & Observability Links
- **3-Minute Demo Video:** `https://youtu.be/kSpBC4LYPME`
- **LangSmith Trace (Success — Visit #9 / #10):** `https://aws.smith.langchain.com/o/b2a43e52-ffbe-4d2f-9579-ae595be352f2/a/shramii-voice-ai-triage/projects/p/ff56da42-8ab0-4086-85c5-2fc0174270d5?peek=01a2b679-09f8-7485-94ef-4295600529a6&peeked_trace=01a2b679-09f8-7485-94ef-4295600529a6&start_time=2026-12-27T07%3A48%3A35.448661Z&peek_project=ff56da42-8ab0-4086-85c5-2fc0174270d5&scroll_to=input`
- **LangSmith Trace (Escalation — TC7 Unknown Cost):** `https://aws.smith.langchain.com/o/b2a43e52-ffbe-4d2f-9579-ae595be352f2/a/shramii-voice-ai-triage/projects/p/ff56da42-8ab0-4086-85c5-2fc0174270d5?peek=01a2b679-0716-72a2-a455-3bb4c74bb631&peeked_trace=01a2b679-0716-72a2-a455-3bb4c74bb631&start_time=2026-12-27T07%3A48%3A34.710184Z&peek_project=ff56da42-8ab0-4086-85c5-2fc0174270d5&scroll_to=input`