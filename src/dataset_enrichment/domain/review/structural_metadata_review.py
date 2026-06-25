from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

ReviewSeverity = Literal["info", "warning", "error"]


class StructuralMetadataReview(BaseModel):
    model_config = ConfigDict(extra="forbid")

    is_reliable: bool = Field(
        description="Whether the structural metadata is reliable enough to use.",
    )
    confidence: float | None = Field(
        None,
        ge=0.0,
        le=1.0,
        description="Confidence in the review.",
    )
    severity: ReviewSeverity = Field(
        "info",
        description="Overall severity of the review.",
    )
    issues: list[str] = Field(
        default_factory=list,
        description="Human-readable problems or warnings found in the metadata.",
    )
    corrected_fields: dict[str, Any] = Field(
        default_factory=dict,
        description="Only fields that should be corrected, if strongly supported by the ABC.",
    )
    summary: str = Field(
        "",
        description="Short summary of the structural metadata quality.",
    )

    @field_validator("issues", mode="before")
    @classmethod
    def _normalize_issues(cls, value: object) -> list[str]:
        if value is None:
            return []
        if isinstance(value, str):
            text = value.strip()
            return [text] if text else []
        if isinstance(value, (list, tuple, set)):
            return [str(item).strip() for item in value if str(item).strip()]
        return []
