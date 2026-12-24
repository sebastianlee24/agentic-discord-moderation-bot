from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal
from uuid import UUID, uuid4


@dataclass
class RunTrace:
    """In-memory details for one Reader invocation."""

    message_id: int
    author_id: int
    message_timestamp: datetime
    channel_id: int
    guild_id: int | None
    run_id: UUID = field(default_factory=uuid4, init=False)
    status: Literal["running", "completed", "failed", "cancelled"] = field(default="running", init=False)
