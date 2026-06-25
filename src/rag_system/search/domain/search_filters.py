from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator


class SearchFilters(BaseModel):
    model_config = ConfigDict(extra="forbid")

    genre: Optional[str] = Field(
        None,
        description="Preferred single genre to include in the search.",
    )
    genres: tuple[str, ...] = Field(
        default_factory=tuple,
        description="Preferred genre alternatives to include in the search, for example jazz or blues.",
    )
    exclude_genres: tuple[str, ...] = Field(
        default_factory=tuple,
        description="Genres that must be excluded from the search.",
    )
    difficulty: Optional[str] = Field(
        None,
        description="Desired difficulty level: beginner, easy, intermediate, upper_intermediate, or advanced.",
    )
    min_difficulty_score: Optional[int] = Field(
        None,
        ge=1,
        le=5,
        description="Minimum difficulty score from 1 to 5.",
    )
    max_difficulty_score: Optional[int] = Field(
        None,
        ge=1,
        le=5,
        description="Maximum difficulty score from 1 to 5.",
    )
    meter: Optional[str] = Field(
        None,
        description="Desired main meter, for example 3/4, 4/4, or 6/8.",
    )
    meter_changes: tuple[str, ...] = Field(
        default_factory=tuple,
        description="Required meter changes, for example 5/4 or 2/4.",
    )
    has_meter_changes: Optional[bool] = Field(
        None,
        description="Whether the score must contain meter changes.",
    )
    key_signature: Optional[str] = Field(
        None,
        description='Desired main key signature, for example "C major", "Am", or "Bb".',
    )
    key_changes: tuple[str, ...] = Field(
        default_factory=tuple,
        description="Required key changes/modulations, for example Bb or Em.",
    )
    has_key_changes: Optional[bool] = Field(
        None,
        description="Whether the score must contain key changes.",
    )
    tempo_category: Optional[str] = Field(
        None,
        description="Desired tempo category: slow, moderate, or fast.",
    )
    min_tempo_bpm: Optional[float] = Field(
        None,
        ge=1,
        description="Minimum allowed tempo in beats per minute.",
    )
    max_tempo_bpm: Optional[float] = Field(
        None,
        ge=1,
        description="Maximum allowed tempo in beats per minute.",
    )
    length_category: Optional[str] = Field(
        None,
        description="Desired length category: short, medium, or long.",
    )
    min_measure_count: Optional[int] = Field(
        None,
        ge=0,
        description="Minimum number of measures required.",
    )
    max_measure_count: Optional[int] = Field(
        None,
        ge=0,
        description="Maximum number of measures allowed.",
    )
    min_unique_chord_count: Optional[int] = Field(
        None,
        ge=0,
        description="Minimum number of unique chord symbols required.",
    )
    max_unique_chord_count: Optional[int] = Field(
        None,
        ge=0,
        description="Maximum number of unique chord symbols allowed.",
    )
    min_chord_density: Optional[float] = Field(
        None,
        ge=0,
        description="Minimum chord symbols per measure required.",
    )
    max_chord_density: Optional[float] = Field(
        None,
        ge=0,
        description="Maximum chord symbols per measure allowed.",
    )
    min_accidental_count: Optional[int] = Field(
        None,
        ge=0,
        description="Minimum number of accidentals required.",
    )
    max_accidental_count: Optional[int] = Field(
        None,
        ge=0,
        description="Maximum number of accidentals allowed.",
    )
    min_repeat_count: Optional[int] = Field(
        None,
        ge=0,
        description="Minimum number of repeats required.",
    )
    max_repeat_count: Optional[int] = Field(
        None,
        ge=0,
        description="Maximum number of repeats allowed.",
    )
    has_lyrics: Optional[bool] = Field(
        None,
        description="Whether the score must contain lyrics.",
    )
    tuplet_types: tuple[str, ...] = Field(
        default_factory=tuple,
        description="Required tuplet types, for example triplet.",
    )
    min_tuplet_count: Optional[int] = Field(
        None,
        ge=0,
        description="Minimum number of tuplets required.",
    )
    instruments: tuple[str, ...] = Field(
        default_factory=tuple,
        description="Required instruments that should appear in the result.",
    )
    complexity_signals: tuple[str, ...] = Field(
        default_factory=tuple,
        description="Required structural complexity signals, for example frequent chord changes or many accidentals.",
    )
    include_tags: tuple[str, ...] = Field(
        default_factory=tuple,
        description="Musical or emotional qualities that should be present.",
    )
    exclude_tags: tuple[str, ...] = Field(
        default_factory=tuple,
        description="Musical or emotional qualities that must be excluded.",
    )

    @model_validator(mode="after")
    def validate_ranges(self) -> "SearchFilters":
        if (
            self.min_tempo_bpm is not None
            and self.max_tempo_bpm is not None
            and self.min_tempo_bpm > self.max_tempo_bpm
        ):
            raise ValueError("min_tempo_bpm cannot be greater than max_tempo_bpm")

        if (
            self.min_difficulty_score is not None
            and self.max_difficulty_score is not None
            and self.min_difficulty_score > self.max_difficulty_score
        ):
            raise ValueError("min_difficulty_score cannot be greater than max_difficulty_score")

        ranges = (
            ("measure_count", self.min_measure_count, self.max_measure_count),
            (
                "unique_chord_count",
                self.min_unique_chord_count,
                self.max_unique_chord_count,
            ),
            ("chord_density", self.min_chord_density, self.max_chord_density),
            ("accidental_count", self.min_accidental_count, self.max_accidental_count),
            ("repeat_count", self.min_repeat_count, self.max_repeat_count),
        )
        for field_name, minimum, maximum in ranges:
            if minimum is not None and maximum is not None and minimum > maximum:
                raise ValueError(
                    f"min_{field_name} cannot be greater than max_{field_name}"
                )

        return self

    def is_empty(self) -> bool:
        return (
            self.genre is None
            and not self.genres
            and not self.exclude_genres
            and self.difficulty is None
            and self.min_difficulty_score is None
            and self.max_difficulty_score is None
            and self.meter is None
            and not self.meter_changes
            and self.has_meter_changes is None
            and self.key_signature is None
            and not self.key_changes
            and self.has_key_changes is None
            and self.tempo_category is None
            and self.min_tempo_bpm is None
            and self.max_tempo_bpm is None
            and self.length_category is None
            and self.min_measure_count is None
            and self.max_measure_count is None
            and self.min_unique_chord_count is None
            and self.max_unique_chord_count is None
            and self.min_chord_density is None
            and self.max_chord_density is None
            and self.min_accidental_count is None
            and self.max_accidental_count is None
            and self.min_repeat_count is None
            and self.max_repeat_count is None
            and self.has_lyrics is None
            and not self.tuplet_types
            and self.min_tuplet_count is None
            and not self.instruments
            and not self.complexity_signals
            and not self.include_tags
            and not self.exclude_tags
        )
