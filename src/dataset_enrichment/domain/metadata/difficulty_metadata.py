from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_validator


class DifficultyLevel(str, Enum):
    BEGINNER = "beginner"
    EASY = "easy"
    INTERMEDIATE = "intermediate"
    UPPER_INTERMEDIATE = "upper_intermediate"
    ADVANCED = "advanced"


class DifficultyMetadata(BaseModel):
    """Difficulty metadata generated during contextual enrichment."""

    model_config = ConfigDict(
        extra="forbid",
        use_enum_values=True,
        str_strip_whitespace=True,
    )

    difficulty: DifficultyLevel = Field(
        description="Estimated difficulty level.",
    )

    explanation: str = Field(
        description="Short explanation of the assigned difficulty.",
    )

    reasons: list[str] = Field(
        default_factory=list,
        description=(
            "Main human-readable reasons supporting the difficulty decision. "
            "Each item should be specific and decision-relevant."
        ),
    )

    metadata_signals: list[str] = Field(
        default_factory=list,
        description=(
            "Signals derived from metadata, such as title, category, tags, "
            "description, stated level, duration, or prerequisites."
        ),
    )

    visual_signals: list[str] = Field(
        default_factory=list,
        description=(
            "Signals derived from visual content, such as diagrams, layout, "
            "text density, visual complexity, labels, formulas, or required interpretation."
        ),
    )

    confidence: float | None = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description=(
            "Overall confidence in the generated metadata, from 0.0 to 1.0. "
            "Use lower values when inputs are ambiguous, incomplete, or conflicting."
        ),
    )

    warnings: list[str] = Field(
        default_factory=list,
        description="Limitations or uncertainty: parser errors, incomplete ABC, missing tempo, messy lyrics, unclear voices.",
    )

    @field_validator(
        "reasons",
        "metadata_signals",
        "visual_signals",
        "warnings",
        mode="before",
    )
    @classmethod
    def normalize_string_lists(cls, value: object) -> list[str]:
        return cls._as_clean_list(value, max_items=8)

    @property
    def score(self) -> int:
        return {
            "beginner": 1,
            "easy": 2,
            "intermediate": 3,
            "upper_intermediate": 4,
            "advanced": 5,
        }[self.difficulty]

    @staticmethod
    def _as_clean_list(
        value: object,
        *,
        max_items: int | None = None,
    ) -> list[str]:
        if value is None:
            return []

        if isinstance(value, str):
            candidates = [value]
        elif isinstance(value, (list, tuple, set)):
            candidates = [str(item) for item in value]
        else:
            return []

        result: list[str] = []
        seen: set[str] = set()

        for item in candidates:
            text = item.strip()
            if not text:
                continue

            key = text.casefold()
            if key in seen:
                continue

            seen.add(key)
            result.append(text)

            if max_items is not None and len(result) >= max_items:
                break

        return result
