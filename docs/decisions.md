# Design decisions

Short records of the choices that shaped HuntOS: what was decided, why, and what was given up.

---

### 1. Local-first, single user
**Decision:** Everything (API, UI, databases, embeddings) runs on localhost.
**Why:** A job search holds sensitive data: resumes, salary floor, application history, interview outcomes.
Keeping it local removes a whole class of risk and makes the data boundary easy to state.
**Trade-off:** No access from other devices; backups are the user's job.

### 2. Human review gate. Nothing submits itself
**Decision:** HuntOS prepares packages. A person approves each one and submits it on the job site.
**Why:** An application is outward-facing and can't be undone. Auto-apply bots also break most job boards' terms.
The gate is part of the architecture: there is no code path that submits.
**Trade-off:** Throughput is capped by review time. The UI is built to make review fast instead.

### 3. Propose-then-verify writing
**Decision:** The LLM returns *proposed* line edits as JSON. Deterministic code accepts or rejects each one
against the source resume.
**Why:** "Please don't invent things" in a prompt is not a guarantee. Checks for new numbers, names, titles and
personal claims are. A rejected edit falls back to the original line, so the output is always grounded.
**Trade-off:** Some good rephrasings get rejected (the checks are conservative). The truth report makes this visible.

### 4. Aggregator API instead of scraping
**Decision:** Jobs come from an aggregator API (JSearch). No automation of logged-in job-board accounts.
**Why:** Stays within platform terms, and is stable and quota-predictable.
**Trade-off:** Coverage depends on the aggregator; the free tier caps volume.

### 5. ChromaDB over pgvector
**Decision:** Local ChromaDB with its default embedding model. No embedding API.
**Why:** At hundreds of chunks, a Postgres server adds operations work for no gain. The real quality lever was
*chunking*: section-based chunks tagged with the resume ID instead of fixed-size windows.
**Revisit when:** All stores consolidate into Postgres.

### 6. Active resume, no hidden fallback
**Decision:** The user keeps a resume library and picks the active one. Matcher and Writer always use the same
resume, and every package records the resume ID and SHA-256. No active resume = a clear error.
**Why:** A silent fallback file once produced documents from the wrong resume.

### 7. Score = 40% embeddings + 60% LLM, with rationale
**Decision:** Blend a cheap similarity signal with an LLM judgement, and always store the "why".
**Why:** Embeddings catch topical fit; the LLM catches seniority, location and salary fit. A score without its
reason can't be trusted or corrected.

### 8. Prompt caching by design
**Decision:** Order prompts so the static part (rules + resume) comes first and is cached; job text comes last.
**Why:** Most input tokens are the same for every job in a run. Caching them makes a full run cost cents,
and every call logs cache reads and writes so the saving is measured, not assumed.

### 9. Tests with synthetic data only
**Decision:** pytest, with synthetic resumes and jobs as fixtures.
**Why:** Real personal data never enters the test suite or the repository.

### 10. Honest about "designed" vs "running"
**Decision:** The docs separate what runs today from what is designed (LangGraph orchestration, Neo4j graph
store, confidence tiers, outcome-driven recalibration).
**Why:** Architecture diagrams that don't match the code mislead the next engineer, and the next interviewer.

### 11. An analytics agent that can only read
**Decision:** The "ask your data" chat gets exactly one tool: run a single SELECT. A SQLite authorizer on a
read-only connection allow-lists tables and blanks free-text columns (recruiter notes, salary talk).
**Why:** An LLM with database access is only as safe as its tool. Enforcing the limits in the database layer,
not the prompt, means a confused or manipulated model still can't write data or read private notes.
**Trade-off:** Some questions need two or three queries instead of one clever one; capped at six tool turns.

### 12. Stage detection without sending email anywhere
**Decision:** Read hiring emails over read-only IMAP and classify them with local rules. Store only subject /
sender / date, and turn each detection into a suggestion the user accepts.
**Why:** Inbox content is among the most sensitive data a person has. Rules cover the common ATS phrasings well,
and "Viewed" is recorded only when a system actually signals it, never guessed.
**Revisit when:** Rule recall proves too low. The next step is Gmail's read-only OAuth scope, with a small model only
for ambiguous messages, as an explicit opt-in.
