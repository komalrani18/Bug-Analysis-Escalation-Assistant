from typing import Literal
from pydantic import BaseModel, Field, model_validator

Bucket = Literal["Environment / Infra", "Permissions / Auth", "Data Quality / Schema", "Configuration", "Product Bug"]
Severity = Literal["P0", "P1", "P2", "P3"]
Status = Literal["Verified Workaround", "Open Product Bug", "Resolved in Release"]


class ReproStep(BaseModel):
    step: str
    verified: bool = Field(description="True only if directly evidenced in the inputs; False if inferred")


class LLMTriage(BaseModel):
    """Schema Gemini must fill (also the packet body)."""
    title: str
    severity: Severity
    bucket: Bucket
    confidence: float = Field(ge=0.0, le=1.0)
    rationale: str
    run_id: str | None = None
    timestamps: list[str] = Field(default_factory=list, description="ISO-8601 when inferable")
    service: str | None = None
    error_codes: list[str] = Field(default_factory=list)
    environment: str | None = None
    affected_scope: str
    field_impact: str
    evidence: list[str] = Field(default_factory=list)
    repro_steps: list[ReproStep] = Field(default_factory=list)
    workaround: str | None = None
    next_steps: list[str] = Field(default_factory=list)


class TriageRequest(BaseModel):
    logs: str = ""
    trace: str = ""
    config: str = ""
    notes: str = ""
    redact: bool = True

    @model_validator(mode="after")
    def _non_empty(self):
        if not any(s.strip() for s in (self.logs, self.trace, self.config, self.notes)):
            raise ValueError("Provide at least one of logs, trace, config, or notes")
        return self


class Match(BaseModel):
    id: int
    title: str
    bucket: Bucket
    status: Status
    score: float
    vector_score: float
    text_score: float
    workaround: str | None = None


class TriageResponse(BaseModel):
    packet: LLMTriage
    matches: list[Match]
    redactions: int
    markdown: str


class SaveRequest(BaseModel):
    packet: LLMTriage
    workaround: str | None = None
    status: Status = "Open Product Bug"
