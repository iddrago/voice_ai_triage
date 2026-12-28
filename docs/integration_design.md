```text
# Integration Design — Plugging Voice AI Agent into an Existing Booking Platform

## Architecture Overview
```
```mermaid
flowchart LR
    BP["Existing Booking Platform"] -->|"POST /v1/calls/batch"| Q["Job Queue (Celery / SQS)"]
    Q --> Orchestrator["LangGraph Voice AI Service"]
    Orchestrator -->|"Outbound Call / DTMF / Speech"| Tel["Telephony Provider (Twilio / Exotel)"]
    Tel -->|"Webhooks: call-status, dtmf, transcript"| Orchestrator
    Orchestrator -->|"PATCH /v1/visits/id & POST /v1/schedule/assign"| BP
    Orchestrator --> PG["PostgreSQL: Source of Truth"]
    Orchestrator --> Mongo["MongoDB: Transcripts & Logs"]
    Orchestrator -->|"Alert Webhook: Critical / DNC / Unknown"| Ops["Human Ops Dashboard / Slack"]
```