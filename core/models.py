# core/models.py
from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field, field_validator


class Mode(str, Enum):
    AI = "ai"
    CLASSIC = "classic"


class AppConfig(BaseModel):
    mode: Mode = Field(default=Mode.CLASSIC)
    target_url: str = Field(...)
    timeout: int = Field(default=30, ge=1, le=300)
    max_retries: int = Field(default=3, ge=0, le=10)

    @field_validator("target_url")
    @classmethod
    def _validate_url(cls, v: str) -> str:
        if not v.startswith(("http://", "https://")):
            raise ValueError("URL must start with http:// or https://")
        return v


class OptionWeight(BaseModel):
    option_text: str = Field(..., min_length=1)
    weight: float = Field(..., ge=0.0, le=1.0)


class QuestionRule(BaseModel):
    question_id: str = Field(..., pattern=r"^[a-zA-Z0-9_-]+$")
    question_type: str = Field(..., min_length=1)
    required: bool = Field(default=False)
    options: list[OptionWeight] = Field(default_factory=list)
    fill_strategy: str = Field(default="random_weighted", min_length=1)
    target_count: int | None = Field(default=None, ge=1)


class FormSchema(BaseModel):
    form_id: str = Field(..., pattern=r"^[a-zA-Z0-9_-]+$")
    title: str = Field(..., min_length=1)
    questions: list[QuestionRule] = Field(..., min_length=1)


class RuleDistribution(BaseModel):
    form_schema: FormSchema
    global_seed: int | None = Field(default=None, ge=0)
    distributions: dict[str, list[float]] = Field(default_factory=dict)
    section_rules: dict[str, list[float]] = Field(default_factory=dict)
    global_default_weights: list[float] = Field(default_factory=list)


class FormField(BaseModel):
    entry_id: str = Field(..., pattern=r"^entry\.\d+$")
    title: str = Field(..., min_length=1)
    field_type: str = Field(..., min_length=1)
    required: bool = Field(default=False)
    options: list[str] = Field(default_factory=list)


class ParsedForm(BaseModel):
    form_id: str | None = Field(default=None)
    title: str = Field(..., min_length=1)
    fields: list[FormField] = Field(..., min_length=1)


class GFormFetchError(Exception):
    """Raised when HTTP request to Google Form fails."""


class GFormParseError(Exception):
    """Raised when FB_PUBLIC_LOAD_DATA_ cannot be extracted from HTML."""


class GFormMappingError(Exception):
    """Raised when raw array structure cannot be mapped to Pydantic models."""


class GridField(FormField):
    rows: list[str] = Field(default_factory=list)
    columns: list[str] = Field(default_factory=list)


class GFormSubmitError(Exception):
    """Raised when form submission fails."""


class SubmissionValidationError(Exception):
    """Raised when submission response cannot be validated."""
