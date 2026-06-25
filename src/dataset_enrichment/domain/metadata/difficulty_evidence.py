from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


class DifficultyEvidence(BaseModel):
    """Textual and structural evidence passed to the LLM."""

    model_config = ConfigDict(extra="forbid")

    title: str = ""
    artists: list[str] = Field(default_factory=list)
    genre: str = ""
    description: str = ""
    analysis: str = ""
    structural: dict[str, Any] = Field(default_factory=dict)

    @field_validator("artists", mode="before")
    @classmethod
    def _normalize_artists(cls, value: object) -> list[str]:
        if value is None:
            return []
        if isinstance(value, str):
            return [value.strip()] if value.strip() else []
        if isinstance(value, (list, tuple, set)):
            return [str(item).strip() for item in value if str(item).strip()]
        return []

    def compact_json(self) -> str:
        return self.model_dump_json(indent=2)
