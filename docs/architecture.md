# Architecture

## The pipeline that runs today

A run is triggered from the dashboard or by a scheduler. Stages are plain `async` Python functions, and progress
streams to the UI.

```mermaid
sequenceDiagram
    participant UI as Dashboard
    participant API as FastAPI
    participant S as Scraper (JSearch)
    participant M as Matcher
    participant W as Writer
    participant T as Truth checker
    participant TR as Tracker
    UI->>API: start run
    API->>S: roles × locations from the profile
    S-->>API: job batch
    API->>API: dedup against processed jobs
    loop each new job
        API->>M: score
        M-->>API: score + rationale (Reasoning Bank, A2A log)
        alt score ≥ threshold
            API->>W: draft package
            W->>T: proposed edits + cover letter
            T-->>W: accepted / rejected edits + warnings
            W-->>TR: resume.md, cover_letter.md, truth_report.json
            TR-->>UI: new item in the job queue
        end
    end
    UI->>TR: human approves or skips
```

## Components

| Component | Responsibility | Notes |
|---|---|---|
| **Scraper** | Fetch jobs from the JSearch aggregator API | Sends role + location only. Quota-aware (~200 requests/month on the free tier). |
| **Matcher** | Title pre-filter → embedding similarity (40%) + LLM fit score (60%) | Cached prompt prefix; rationale stored with each score. |
| **Writer** | Proposes resume edits + drafts a cover letter as structured JSON | Uses the user's *active* resume; records which resume and its hash in each package. |
| **Truth checker** | Deterministic verification of every proposed edit | Plain code, no LLM. See [../snippets/truth_checks.py](../snippets/truth_checks.py). |
| **Tracker** | Application lifecycle, timeline events, follow-up reminders, desktop notifications | SQLite. |
| **Reasoning Bank** | Every decision with rationale and confidence | SQLite + JSON trace files. |
| **A2A log** | Every agent-to-agent message (typed envelope) | JSONL, append-only. |
| **Cost log** | Tokens, cache reads and writes, dollars per agent | Powers the cost dashboard. |
| **Insights** | Funnel vs. benchmarks, read-only SQL chat agent, email stage suggestions | Read-only by construction; see decisions 11–12. |

## Storage — all local

| Store | Holds |
|---|---|
| SQLite `episodic.db` | Applications, timeline events |
| SQLite `reasoning.db` + JSON traces | Agent decisions |
| SQLite `costs.db` | API usage |
| ChromaDB (local embedding model) | Resume sections, for similarity |
| JSON | User profile / preferences |
| `output/{job_id}/` | Generated packages + `meta.json` + `truth_report.json` |

## Data boundaries

| Leaves the machine | To | Never sent |
|---|---|---|
| Job text, resume text, writing preferences | LLM API (scoring / writing) | API keys, unrelated files |
| Role + location search terms | Job aggregator API | Resume, personal details |
| Application statuses, stages, agent rationales (chat questions only; notes blanked) | LLM API | Preferences, salary floor, free-text notes, email content |

## Dashboard

React + Vite single-page app on localhost: Job queue (review loop), Applications, Agent monitor, A2A flow,
Reasoning Bank, Memory layers, Ontology graph (vis-network), Insights (funnel, chat, email suggestions), Cost dashboard, Preferences.
