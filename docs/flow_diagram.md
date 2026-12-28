# Agent Flow Diagram (LangGraph)

```mermaid
flowchart TD
    Start([Start: Visit Loaded from Postgres]) --> Calling[Calling Agent<br/>IVR Prompt: 1 Confirm / 2 Cancel / 3 Reschedule]
    Calling -->|Saves DTMF/Outcome to call_responses| Route{route_after_calling}

    Route -->|1: Confirmed or 3: Reschedule| Detail[Detail Agent<br/>Groq LLM Structured Output + Hindi/English JSON]
    Route -->|2: Cancel, Invalid Key, No Answer| Decision[Decision Agent<br/>Schedule + Waitlist Backfill + Reason]

    Detail -->|Intent == question| RAG[FAQ & Price RAG<br/>TF-IDF + Threshold]
    RAG --> Decision
    Detail -->|Confirm / Cancel Override / Ambiguous / Urgent / DNC| Decision

    Decision -->|Writes final_schedule<br/>UNIQUE tech+date+slot| PG[(PostgreSQL)]
    Decision -->|Logs transcript, JSON, reason<br/>needs_human flag| Mongo[(MongoDB)]

    Decision --> Check{needs_human?}
    Check -->|True| Human([Human Handoff Queue])
    Check -->|False| Done([End: Scheduled / Backfilled / Pending Retry])