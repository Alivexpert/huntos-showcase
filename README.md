# HuntOS

**A local-first, multi-agent AI system that finds, scores and tailors job applications, and never submits one without a human.**

### ▶ [Try the interactive demo](https://alivexpert.github.io/huntos-showcase/demo/): runs in your browser, nothing to install

> The demo is the real dashboard UI loaded with a fictional persona's data. Click around, approve jobs, log
> interview stages, and ask the analytics chat questions (recorded answers). Changes stay in your browser tab.
> Live AI calls and job search run only in the local app.

<!-- hero.gif: 20-second walkthrough (Why? → Tailored resume → Approve → Applications) -->
![HuntOS job queue with matcher rationale](images/01-job-queue-why.png)

> **Source code is private.** This repository is a showcase: architecture, design decisions, screenshots and
> a few code excerpts. I'm happy to walk through the full codebase live in an interview.
>
> All data in the screenshots is **fictional** (persona "Alex Morgan", made-up companies).

---

## What it does

| | |
|---|---|
| **Finds** | Pulls jobs from an aggregator API (JSearch) for the roles and locations in your profile, and de-duplicates them against everything already processed. |
| **Scores** | Each job gets a fit score that blends embedding similarity to your resume (40%) with an LLM judgement (60%). Every score comes **with its written rationale**. |
| **Tailors** | The Writer agent *proposes* line-level edits to your resume and drafts a cover letter. **Code then verifies every edit**: no new employers, numbers, tools, job titles or personal claims. |
| **Gates** | Nothing is sent automatically. You review each package, approve or skip, and submit it yourself. |
| **Tracks** | Draft → Sent → Interview → Offer, with follow-up reminders and a full timeline per application. |
| **Explains** | Every agent decision is stored in a Reasoning Bank, and every agent-to-agent message in a typed A2A log. |
| **Analyses** | An Insights page compares your funnel (applied → screen → interview round → offer) to cited market benchmarks. You can ask questions of your own data in plain English; Claude answers with **read-only** SQL and shows the queries it ran. |

## How it works

```mermaid
flowchart TB
    A[JSearch API] --> B[Dedup]
    B --> C[Matcher<br/>embeddings 40% + LLM 60%]
    C -->|score ≥ threshold| D[Writer<br/>proposes edits]
    D --> E[Truth checker<br/>code, no LLM]
    E --> F[Job queue]
    F -->|human approves| G[Tracker]
    C -. every decision .-> R[(Reasoning Bank)]
    D -. typed messages .-> M[(A2A log)]
    C -. tokens + cache .-> K[(Cost log)]
```

Everything runs on **localhost**: FastAPI backend, React dashboard, SQLite + ChromaDB storage.
The only data leaving the machine is what the LLM needs to score and write (job text and resume text),
plus search queries (role and location only) to the job API. More in [docs/architecture.md](docs/architecture.md).

## Screenshots

| | |
|---|---|
| ![Applications tracker](images/03-applications.png) **Applications.** Every application from draft to offer, follow-ups flagged. | ![Ontology graph](images/08-ontology.png) **Ontology graph.** Person → jobs → companies → required skills. |
| ![Reasoning bank](images/04-reasoning-bank.png) **Reasoning Bank.** An audit trail of every agent decision with confidence. | ![Agent monitor](images/05-agent-monitor.png) **Agent monitor.** Who talked to whom, what was decided, in what order. |
| ![Tailored resume](images/02-job-queue-resume.png) **Tailored resume.** A preview before approval. | ![Cost dashboard](images/07-costs.png) **Costs.** Token spend and prompt-cache savings per agent. |

### Insights

![Insights: funnel vs market](images/09-insights.png)
**Funnel vs. market.** Your conversion at each stage next to published benchmarks, each with its source.

![Ask your data](images/11-ask-your-data.png)
**Ask your data.** Plain-English questions answered from your own records. Every answer lists the read-only queries behind it.

A2A message flow: [images/06-a2a-flow.png](images/06-a2a-flow.png)

## Engineering highlights

- **Truthful by construction.** The LLM only *proposes* edits as JSON, and deterministic checks decide what ships:
  same line ID and original text, no new numbers, no new proper nouns, no new job titles in the summary,
  no availability / relocation / work-authorization / salary claims, and a length bound.
  Rejected edits fall back to the original line. Cover letters get the same checks as warnings.
  → [snippets/truth_checks.py](snippets/truth_checks.py)
- **Reasons, not just scores.** The Matcher returns a rationale with every score, and it is shown next to the number
  in the UI. → [snippets/matcher_scoring.py](snippets/matcher_scoring.py)
- **Typed agent messages.** Agents communicate through a small A2A envelope (sender, receiver, type, payload,
  confidence, reasoning reference, parent task), so any output can be traced back through the chain.
  → [snippets/a2a_message.py](snippets/a2a_message.py)
- **Auditable decisions.** Each decision is written to SQLite *and* a JSON trace, linked by ID from the message log.
  → [snippets/reasoning_trace.py](snippets/reasoning_trace.py)
- **Cost-aware.** The static prompt prefix (rules + resume) is cached, so each job pays only for its own text.
  A full run costs cents, and every call is logged with cache-read and cache-write tokens.
- **Safe analytics agent.** The chat's only tool is a SQL runner behind a SQLite authorizer: read-only connection,
  allow-listed tables, free-text notes blanked before anything leaves the machine. Writes, PRAGMA and ATTACH are rejected and tested. → [snippets/sql_guard.py](snippets/sql_guard.py)
- **Local-first stage detection.** Hiring emails are read over read-only IMAP and classified by local rules. No email
  text goes to any API, and each detected stage is a suggestion the user accepts.
- **Human gate as architecture.** The system prepares; the person decides. There is no code path that submits an
  application or messages a recruiter.

## Tech stack

- **Backend:** Python 3.12 · FastAPI · asyncio · APScheduler · Pydantic v2 · Anthropic Claude (Sonnet) · ChromaDB (local embeddings) · SQLite · python-docx
- **Frontend:** React 18 · Vite · Tailwind CSS · vis-network
- **Quality:** pytest with synthetic fixtures only. No real personal data in tests.

## Design decisions

The interesting part is often *why*. See [docs/decisions.md](docs/decisions.md): local-first storage,
ChromaDB over pgvector, an aggregator API instead of scraping, propose-then-verify writing,
and the human review gate.

## What's real vs. designed

I keep this honest because it's the first thing a good interviewer asks.

| Running today | Designed / on the roadmap |
|---|---|
| JSearch → Matcher → Writer → Tracker pipeline (hand-written async stages) | LangGraph orchestration |
| Ontology graph built from SQLite | Neo4j as the graph store |
| Sonnet for scoring and writing | Haiku for cheaper scoring |
| Human approve / skip on every package | Confidence tiers ("ready to send" vs "review required") |
| Outcomes and reasoning *captured* | Outcomes *fed back* to recalibrate the Matcher |
| Insights: funnel vs. benchmarks, ask-your-data chat, email stage suggestions | Employer intel (news / hiring signals for companies in the pipeline) |

## About

Built by **Ashutosh Sonawane** as a production-style personal system: real APIs, real costs, real guardrails.
Source walkthrough available on request.

<!-- Contact: add LinkedIn URL here -->
