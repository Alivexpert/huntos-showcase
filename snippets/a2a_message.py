# Excerpt from HuntOS (a2a/message.py) — the typed envelope every agent-to-agent message uses.
# Every message can be traced: reasoning_ref points at the decision that produced it,
# parent_task_id links it to the message that triggered it.
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
import uuid


@dataclass
class A2AMessage:
    sender: str
    receiver: str
    message_type: str          # job_batch | scored_jobs | generated_docs | status_update
    payload: dict[str, Any]
    confidence: float = 0.0
    reasoning_ref: str = ""    # pointer to ReasoningTrace id in SQLite
    task_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    parent_task_id: str = ""
    timestamp: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> dict:
        return {
            "task_id": self.task_id,
            "parent_task_id": self.parent_task_id,
            "sender": self.sender,
            "receiver": self.receiver,
            "message_type": self.message_type,
            "payload": self.payload,
            "confidence": self.confidence,
            "reasoning_ref": self.reasoning_ref,
            "timestamp": self.timestamp.isoformat(),
        }


# Usage (from the Matcher):
#
#   ref = bank.write(ReasoningTrace(agent="matcher", decision_type=decision,
#                                   input_ref=job.id, rationale=rationale, confidence=score))
#   router.send_sync(A2AMessage(
#       sender="matcher",
#       receiver="writer" if score >= MATCH_THRESHOLD else "orchestrator",
#       message_type="scored_jobs",
#       payload={"job_id": job.id, "score": score, "decision": decision},
#       confidence=score, reasoning_ref=ref,
#   ))
