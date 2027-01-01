from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

AccessLevel = Literal["public", "internal"]


class Document(BaseModel):
    id: str
    title: str
    version: str
    file: str
    source_url: str
    numbering: Literal["numbered", "pages"]
    access: AccessLevel


class Chunk(BaseModel):
    id: str
    doc_id: str
    doc_title: str
    version: str
    source_url: str
    clause: str
    heading: str = ""
    page: int | None = None
    access_level: AccessLevel
    content: str


class AskRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: str = Field(min_length=5, max_length=500)


class DraftCitation(BaseModel):
    passage: str
    quote: str


class DraftAnswer(BaseModel):
    """What the model returns, before any of it is trusted."""

    answerable: bool
    answer: str
    citations: list[DraftCitation]
    confidence: Literal["high", "medium", "low"]


class Citation(BaseModel):
    document: str
    version: str
    clause: str
    page: int | None
    quote: str
    url: str


class AskResponse(BaseModel):
    answered: bool
    answer: str
    citations: list[Citation]
    confidence: Literal["high", "medium", "low"] | None
    trace_id: str
    notice: str = (
        "AI-generated summary of public documents. Not legal advice. Check the cited clause."
    )
