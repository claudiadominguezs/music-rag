from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


LengthCategory = Literal["short", "medium", "long"]
TempoCategory = Literal["slow", "moderate", "fast"]
ParserUsed = Literal["regex", "music21", "mixed"]


class StructuralMetadata(BaseModel):
    """Objective metadata extracted from an ABC leadsheet."""

    model_config = ConfigDict(extra="forbid")

    # Core musical metadata
    meter: str | None = None
    meter_changes: list[str] = Field(default_factory=list)
    has_meter_changes: bool = False
    meter_change_count: int = Field(0, ge=0)

    key_signature: str | None = None
    key_changes: list[str] = Field(default_factory=list)
    has_key_changes: bool = False
    key_change_count: int = Field(0, ge=0)

    tempo_bpm: int | None = Field(None, ge=0)
    tempo_text: str | None = None
    tempo_category: TempoCategory | None = None
    tempo_beat_unit: str | None = None

    estimated_duration_seconds: float | None = Field(None, ge=0)
    length_category: LengthCategory | None = None

    has_lyrics: bool = False
    instruments: list[str] = Field(default_factory=list)

    # ABC header metadata
    unit_note_length: str | None = None  # como se interpretan las duraciones de las notas en el ABC

    # Technical counts
    duration_quarter_length: float | None = Field(None, ge=0)
    measure_count: int = Field(0, ge=0)
    note_count: int = Field(0, ge=0)
    rest_count: int = Field(0, ge=0)
    chord_symbol_count: int = Field(0, ge=0)
    unique_chord_count: int = Field(0, ge=0)
    accidental_count: int = Field(0, ge=0)
    tuplet_count: int = Field(0, ge=0)
    tuplet_type_counts: dict[str, int] = Field(default_factory=dict)

    grace_note_count: int = Field(0, ge=0)
    repeat_count: int = Field(0, ge=0)
    midi_programs: list[int] = Field(default_factory=list)

    # Derived difficulty evidence
    note_density: float | None = Field(None, ge=0)
    chord_density: float | None = Field(None, ge=0)
    complexity_signals: list[str] = Field(default_factory=list)

    # Parser diagnostics
    parser_used: ParserUsed = "regex"
    parser_warnings: list[str] = Field(default_factory=list)


