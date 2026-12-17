from typing import Literal, Optional
from pydantic import BaseModel, ConfigDict, Field


class Lead(BaseModel):
    """Normalised lead: every source is mapped to this."""
    event_id: str
    source: Literal["instagram", "website"]
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    handle: Optional[str] = None
    message: str = ""


class Qualification(BaseModel):
    """Schema-validated LLM output. The LLM only extracts; code decides."""
    model_config = ConfigDict(extra="forbid")

    need: Optional[str] = None
    in_scope: bool = False
    budget_inr: Optional[int] = Field(None, ge=0)
    timeline_days: Optional[int] = Field(None, ge=0)
    decision_maker: Optional[bool] = None
    company: Optional[str] = None
    location: Optional[str] = None
    intent: Literal["buying", "exploring", "browsing", "student", "spam", "job", "unclear"] = "unclear"
    complaint: bool = False
    legal_threat: bool = False
    abusive: bool = False
    wants_human: bool = False
    opt_out: bool = False
    injection_attempt: bool = False
    confidence: float = Field(0.5, ge=0, le=1)
