from dataclasses import dataclass, field
from typing import Any


@dataclass(kw_only=True)
class SheetMusic:
    youtube_id: str
    title: str
    artists: tuple[str, ...]
    genre: str = ""
    background: str = ""
    description: str = ""
    scene: str = ""
    analysis: str = ""
    leadsheet: str = ""

    # Contextual enrichment
    difficulty: str = ""
    difficulty_score: int | None = None
    difficulty_explanation: str = ""
    difficulty_reasons: tuple[str, ...] = ()
    difficulty_metadata_signals: tuple[str, ...] = ()

    # Structural enrichment
    meter: str = ""
    meter_changes: tuple[str, ...] = ()
    has_meter_changes: bool | None = None
    meter_change_count: int = 0
    key_signature: str = ""
    key_changes: tuple[str, ...] = ()
    has_key_changes: bool | None = None
    key_change_count: int = 0
    tempo_bpm: int | None = None
    tempo_text: str = ""
    tempo_category: str = ""
    length_category: str = ""
    duration_seconds: float | None = None
    duration_quarter_length: float | None = None
    measure_count: int = 0
    unique_chord_count: int = 0
    chord_density: float | None = None
    accidental_count: int = 0
    repeat_count: int = 0
    complexity_signals: tuple[str, ...] = ()
    has_lyrics: bool | None = None
    tuplet_count: int = 0
    tuplet_type_counts: dict[str, int] = field(default_factory=dict)

    # Rendered sheetmusic
    score_pdf_path: str = ""
    score_page_image_paths: tuple[str, ...] = ()

    # Backwards-compatible semantic fields
    instruments: tuple[str, ...] = ()
    style_tags: tuple[str, ...] = ()

    def as_json(self) -> dict[str, Any]:
        return {
            "youtube_id": self.youtube_id,
            "title": self.title,
            "artists": list(self.artists),
            "genre": self.genre,
            "background": self.background,
            "description": self.description,
            "scene": self.scene,
            "analysis": self.analysis,
            "leadsheet": self.leadsheet,
            "difficulty": self.difficulty,
            "difficulty_score": self.difficulty_score,
            "difficulty_explanation": self.difficulty_explanation,
            "difficulty_reasons": list(self.difficulty_reasons),
            "difficulty_metadata_signals": list(self.difficulty_metadata_signals),
            "meter": self.meter,
            "meter_changes": list(self.meter_changes),
            "has_meter_changes": self.has_meter_changes,
            "meter_change_count": self.meter_change_count,
            "key_signature": self.key_signature,
            "key_changes": list(self.key_changes),
            "has_key_changes": self.has_key_changes,
            "key_change_count": self.key_change_count,
            "tempo_bpm": self.tempo_bpm,
            "tempo_text": self.tempo_text,
            "tempo_category": self.tempo_category,
            "length_category": self.length_category,
            "duration_seconds": self.duration_seconds,
            "duration_quarter_length": self.duration_quarter_length,
            "measure_count": self.measure_count,
            "unique_chord_count": self.unique_chord_count,
            "chord_density": self.chord_density,
            "accidental_count": self.accidental_count,
            "repeat_count": self.repeat_count,
            "complexity_signals": list(self.complexity_signals),
            "has_lyrics": self.has_lyrics,
            "tuplet_count": self.tuplet_count,
            "tuplet_type_counts": dict(self.tuplet_type_counts),
            "score_pdf_path": self.score_pdf_path,
            "score_page_image_paths": list(self.score_page_image_paths),
            "instruments": list(self.instruments),
            "style_tags": list(self.style_tags),
        }

    def to_elastic_document(self) -> dict[str, Any]:
        doc = self.as_json()
        doc["score_id"] = self.youtube_id

        return doc

    @staticmethod
    def from_dict(data: dict[str, Any]) -> "SheetMusic":
        return SheetMusic(
            youtube_id=SheetMusic.to_str(data.get("youtube_id", "")),
            title=SheetMusic.to_str(data.get("title", "")),
            artists=SheetMusic.to_str_tuple(data.get("artists", [])),
            genre=SheetMusic.to_str(data.get("genre", "")),
            background=SheetMusic.to_str(data.get("background", "")),
            description=SheetMusic.to_str(data.get("description", "")),
            scene=SheetMusic.to_str(data.get("scene", "")),
            analysis=SheetMusic.to_str(data.get("analysis", "")),
            leadsheet=SheetMusic.to_str(data.get("leadsheet", "")),
            difficulty=SheetMusic.to_str(data.get("difficulty", "")),
            difficulty_score=SheetMusic.to_optional_int(data.get("difficulty_score")),
            difficulty_explanation=SheetMusic.to_str(data.get("difficulty_explanation", "")),
            difficulty_reasons=SheetMusic.to_str_tuple(data.get("difficulty_reasons", [])),
            difficulty_metadata_signals=SheetMusic.to_str_tuple(data.get("difficulty_metadata_signals", [])),
            meter=SheetMusic.to_str(data.get("meter", "")),
            meter_changes=SheetMusic.to_str_tuple(data.get("meter_changes", [])),
            has_meter_changes=SheetMusic.to_optional_bool(data.get("has_meter_changes")),
            meter_change_count=SheetMusic.to_int(data.get("meter_change_count")),
            key_signature=SheetMusic.to_str(data.get("key_signature", "")),
            key_changes=SheetMusic.to_str_tuple(data.get("key_changes", [])),
            has_key_changes=SheetMusic.to_optional_bool(data.get("has_key_changes")),
            key_change_count=SheetMusic.to_int(data.get("key_change_count")),
            tempo_bpm=SheetMusic.to_optional_int(data.get("tempo_bpm")),
            tempo_text=SheetMusic.to_str(data.get("tempo_text", "")),
            tempo_category=SheetMusic.to_str(data.get("tempo_category", "")),
            length_category=SheetMusic.to_str(data.get("length_category", "")),
            duration_seconds=SheetMusic.to_optional_float(
                data.get("duration_seconds", data.get("estimated_duration_seconds"))
            ),
            duration_quarter_length=SheetMusic.to_optional_float(data.get("duration_quarter_length")),
            measure_count=SheetMusic.to_int(data.get("measure_count")),
            unique_chord_count=SheetMusic.to_int(data.get("unique_chord_count")),
            chord_density=SheetMusic.to_optional_float(data.get("chord_density")),
            accidental_count=SheetMusic.to_int(data.get("accidental_count")),
            repeat_count=SheetMusic.to_int(data.get("repeat_count")),
            complexity_signals=SheetMusic.to_str_tuple(data.get("complexity_signals", [])),
            has_lyrics=SheetMusic.to_optional_bool(data.get("has_lyrics")),
            tuplet_count=SheetMusic.to_int(data.get("tuplet_count")),
            tuplet_type_counts=SheetMusic.to_int_dict(data.get("tuplet_type_counts", {})),
            score_pdf_path=SheetMusic.to_str(data.get("score_pdf_path", "")),
            score_page_image_paths=SheetMusic._resolve_score_page_image_paths(data),
            instruments=SheetMusic.to_str_tuple(
                data.get("instruments", data.get("instrumentation", []))
            ),
            style_tags=SheetMusic.to_str_tuple(data.get("style_tags", [])),
        )

    @staticmethod
    def to_str(value: object) -> str:
        if value is None:
            return ""
        return str(value).strip()

    @staticmethod
    def to_int(value: object) -> int:
        return SheetMusic.to_optional_int(value) or 0

    @staticmethod
    def to_optional_int(value: object) -> int | None:
        if value is None or value == "":
            return None
        try:
            return int(float(value))
        except (TypeError, ValueError):
            return None

    @staticmethod
    def to_optional_float(value: object) -> float | None:
        if value is None or value == "":
            return None
        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    @staticmethod
    def to_optional_bool(value: object) -> bool | None:
        if value is None or value == "":
            return None
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            lowered = value.strip().lower()
            if lowered in {"true", "1", "yes", "y"}:
                return True
            if lowered in {"false", "0", "no", "n"}:
                return False
        return bool(value)

    @staticmethod
    def to_str_tuple(value: object) -> tuple[str, ...]:
        if value is None:
            return tuple()
        if isinstance(value, str):
            cleaned = value.strip()
            return (cleaned,) if cleaned else tuple()
        if isinstance(value, (list, tuple, set)):
            return tuple(str(item).strip() for item in value if str(item).strip())
        return tuple()

    @staticmethod
    def _resolve_score_page_image_paths(data: dict[str, Any]) -> tuple[str, ...]:
        paths = SheetMusic.to_str_tuple(
            data.get(
                "score_page_image_paths",
                data.get(
                    "score_image_paths",
                    data.get("difficulty_score_image_paths", []),
                ),
            )
        )
        if paths:
            return paths

        preview_path = SheetMusic.to_str(data.get("preview_png_path", ""))
        return (preview_path,) if preview_path else tuple()

    @staticmethod
    def to_float_tuple(value: object) -> tuple[float, ...]:
        if not isinstance(value, (list, tuple)):
            return tuple()
        result: list[float] = []
        for item in value:
            try:
                result.append(float(item))
            except (TypeError, ValueError):
                continue
        return tuple(result)

    @staticmethod
    def to_int_dict(value: object) -> dict[str, int]:
        if not isinstance(value, dict):
            return {}
        result: dict[str, int] = {}
        for key, item in value.items():
            parsed = SheetMusic.to_optional_int(item)
            if parsed is not None:
                result[str(key)] = parsed
        return result
