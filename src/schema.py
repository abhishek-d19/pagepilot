"""Pydantic schema for structured JEE Physics chapter content."""

from typing import Literal, Optional
from pydantic import BaseModel, Field


class Item(BaseModel):
    """A single theory block or multiple-choice question in a chapter."""

    item_id: str = Field(description="Unique ID, e.g. 'theory_1' or 'q_1'")
    type: Literal["theory", "question"]
    number: Optional[int] = Field(
        default=None, description="Question number (null for theory blocks)"
    )
    topic: str = Field(description="Sub-topic name, e.g. '1D Motion'")
    difficulty: Optional[Literal["easy", "medium", "hard"]] = Field(
        default=None, description="Difficulty level (null for theory blocks)"
    )
    stem: str = Field(
        description="Main text with all math formatted as inline LaTeX between $...$"
    )
    options: Optional[dict[str, str]] = Field(
        default=None, description="Map of option keys (A-D) to option text, or null"
    )
    correct_answer: Optional[Literal["A", "B", "C", "D"]] = Field(
        default=None, description="Correct option letter A-D, or null if missing"
    )
    raw_answer: Optional[str] = Field(
        default=None,
        description="Answer exactly as written in the manuscript (e.g. 'E', 'B'), or null if missing",
    )
    answer_format: Optional[Literal["single", "multi", "integer"]] = Field(
        default=None,
        description="Answer format: 'single', 'multi', or 'integer' (inferred in QA if null)",
    )
    solution: Optional[str] = Field(
        default=None, description="Step-by-step solution with $...$ math, or null"
    )
    figures: list[str] = Field(
        default_factory=list, description="Referenced figure filenames, e.g. ['fig_q2.png']"
    )


class Chapter(BaseModel):
    """Structured representation of a textbook/module chapter."""

    title: str
    subject: str
    items: list[Item]
