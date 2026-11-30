from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class StudyCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    research_questions: str = ""


class ParticipantCreate(BaseModel):
    label: str = Field(min_length=1, max_length=64)


class ParticipantOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    label: str
    created_at: datetime


class StudyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    research_questions: str
    created_at: datetime
    participants: list[ParticipantOut] = []


class SegmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    position: int
    speaker: str
    start_ms: int
    end_ms: int
    text: str


class MaterialOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    study_id: str
    filename: str
    content_type: str
    size_bytes: int
    status: str
    error: str | None
    created_at: datetime


class MaterialDetail(MaterialOut):
    segments: list[SegmentOut] = []


class MomentCreate(BaseModel):
    timestamp_ms: int = Field(ge=0)
    question: str = Field(min_length=1)
    reason: str = ""


class MomentUpdate(BaseModel):
    status: Literal["confirmed", "removed"] | None = None
    question: str | None = Field(default=None, min_length=1)


class MomentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    material_id: str
    timestamp_ms: int
    reason: str
    question: str
    source: str
    status: str
    created_at: datetime


class MomentEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    moment_id: str
    action: str
    actor: str
    detail: dict
    created_at: datetime


InterviewMode = Literal["ai_leads", "ai_asks_first", "researcher_leads"]


class InterviewCreate(BaseModel):
    mode: InterviewMode = "ai_leads"
    budget_minutes: int = Field(default=45, ge=1, le=240)
    max_followups: int = Field(default=2, ge=0, le=10)


class TextIn(BaseModel):
    text: str = Field(min_length=1)


class ApproveIn(BaseModel):
    text: str | None = None


class ModeIn(BaseModel):
    mode: InterviewMode


class TurnOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    position: int
    speaker: str
    text: str
    moment_id: str | None


class InterviewEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    position: int
    type: str
    detail: dict
    created_at: datetime


class InterviewOut(BaseModel):
    id: str
    material_id: str
    mode: str
    state: str
    budget_seconds: int
    elapsed_seconds: int
    remaining_seconds: int
    moments_total: int
    moment_index: int
    current_moment: MomentOut | None
    moment_seconds: int
    moment_allowance_seconds: int
    followups_used: int
    max_followups: int
    pending_question: str | None
    suggested_question: str | None
    last_decision: dict | None
    finished_reason: str | None
    turns: list[TurnOut]


class CodeCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str = ""


class CodeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    description: str


class CodingCreate(BaseModel):
    turn_position: int = Field(ge=0)
    code_id: str


class CodingUpdate(BaseModel):
    status: Literal["accepted", "rejected"]


class CodingOut(BaseModel):
    id: str
    turn_position: int
    code_id: str
    code_name: str
    confidence: float
    rationale: str
    source: str
    status: str


class CodedTurn(BaseModel):
    position: int
    text: str
    moment_id: str | None
    codings: list[CodingOut]


class CodingSummary(BaseModel):
    interview_id: str
    needs_review: int
    turns: list[CodedTurn]


class ReplayDifference(BaseModel):
    position: int
    recorded: dict | None
    replayed: dict | None


class ReplayOut(BaseModel):
    matches: bool
    recorded_events: int
    replayed_events: int
    first_difference: ReplayDifference | None
