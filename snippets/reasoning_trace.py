# Excerpt from HuntOS (reasoning_bank/store.py) — every agent decision is logged twice:
# a SQLite row (queryable, powers the Reasoning Bank UI) and a JSON trace file (portable, diffable).
import json
import sqlite3
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime


@dataclass
class ReasoningTrace:
    agent: str              # matcher | writer | tracker
    decision_type: str      # score | skip | generate | generate_failed | follow_up
    input_ref: str          # job id the decision is about
    rationale: str          # human-readable "why", shown next to the score in the UI
    confidence: float
    outcome: str = ""       # filled in later (interview / rejected / offer) for feedback learning
    id: str = field(default_factory=lambda: f"rb-{str(uuid.uuid4())[:8]}")
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())


class ReasoningBank:
    def write(self, trace: ReasoningTrace) -> str:
        with sqlite3.connect(str(DB_PATH)) as conn:
            conn.execute(
                "INSERT OR IGNORE INTO traces VALUES (?,?,?,?,?,?,?,?)",
                (trace.id, trace.agent, trace.decision_type, trace.input_ref,
                 trace.rationale, trace.confidence, trace.outcome, trace.timestamp),
            )
        (REASONING_DIR / f"{trace.id}.json").write_text(json.dumps(asdict(trace), indent=2))
        return trace.id

    def update_outcome(self, trace_id: str, outcome: str) -> None:
        with sqlite3.connect(str(DB_PATH)) as conn:
            conn.execute("UPDATE traces SET outcome=? WHERE id=?", (outcome, trace_id))
