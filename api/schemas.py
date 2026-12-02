"""Request bodies of the web API (responses are plain JSON dicts built in api/core.py)."""
from typing import Literal

from pydantic import BaseModel, Field

from .core import MC_MAX, SessionConfig


class Session(BaseModel):
    kind: Literal["fitted", "new"] = "fitted"
    session: int | None = None
    overrides: dict[str, float | int | bool | str] = Field(default_factory=dict)
    record_ms: float = 100.0
    bank_reach: float | None = None

    def config(self):
        return SessionConfig(kind=self.kind, session=self.session, overrides=dict(self.overrides),
                             record_ms=self.record_ms, bank_reach=self.bank_reach)


class CommandRequest(BaseModel):
    command: str = Field(min_length=1, max_length=20000)
    session: Session = Field(default_factory=Session)


class MonteCarloRequest(CommandRequest):
    n: int = Field(60, ge=1, le=MC_MAX)
    seed: int = 0


class ReplayRequest(BaseModel):
    session: Session = Field(default_factory=Session)
