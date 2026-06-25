from pathlib import Path
from typing import Any

from src.dataset_enrichment.domain.metadata.difficulty_metadata import DifficultyMetadata
from src.dataset_enrichment.domain.metadata.structural_metadata import StructuralMetadata


DATASET_STRUCTURAL_FIELDS = (
    "meter",
    "meter_changes",
    "has_meter_changes",
    "meter_change_count",
    "key_signature",
    "key_changes",
    "has_key_changes",
    "key_change_count",
    "tempo_bpm",
    "tempo_text",
    "tempo_category",
    "length_category",
    "measure_count",
    "has_lyrics",
    "unique_chord_count",
    "chord_density",
    "accidental_count",
    "tuplet_type_counts",
    "repeat_count",
    "complexity_signals",
)

STRING_DATASET_STRUCTURAL_FIELDS = (
    "meter",
    "key_signature",
    "tempo_text",
    "tempo_category",
    "length_category",
)

DIFFICULTY_STRUCTURAL_EVIDENCE_FIELDS = (
    "meter",
    "has_meter_changes",
    "meter_change_count",
    "has_key_changes",
    "key_change_count",
    "tempo_bpm",
    "tempo_category",
    "length_category",
    "measure_count",
    "unique_chord_count",
    "chord_density",
    "accidental_count",
    "tuplet_type_counts",
    "repeat_count",
    "complexity_signals",
    "duration_quarter_length",
    "estimated_duration_seconds",
    "note_count",
    "rest_count",
    "chord_symbol_count",
    "note_density",
    "tuplet_count",
    "grace_note_count",
    "instruments",
)

STRUCTURAL_REPORT_FIELDS = (
    "parser_used",
    "parser_warnings",
    "unit_note_length",
    "tempo_beat_unit",
    "midi_programs",
)

DATASET_DIFFICULTY_FIELDS = (
    "difficulty",
    "difficulty_score",
    "difficulty_explanation",
    "difficulty_reasons",
    "difficulty_metadata_signals",
)

DIFFICULTY_DATASET_FIELD_MAPPING = {
    "difficulty": "difficulty",
    "difficulty_explanation": "explanation",
    "difficulty_reasons": "reasons",
    "difficulty_metadata_signals": "metadata_signals",
}

REPORT_ONLY_DIFFICULTY_FIELDS = (
    "difficulty_visual_signals",
    "difficulty_confidence",
    "difficulty_warnings",
    "difficulty_score_image_paths",
)

DIFFICULTY_SCORE_BY_LEVEL = {
    "beginner": 1,
    "easy": 2,
    "intermediate": 3,
    "upper_intermediate": 4,
    "advanced": 5,
}


def add_structural_metadata_to_dataset_row(
    row: dict[str, Any],
    *,
    structural: StructuralMetadata,
) -> dict[str, Any]:
    """Return a dataset row enriched with structural metadata."""
    enriched = dict(row)
    enriched["structural_difficulty_evidence"] = (
        build_structural_evidence_for_difficulty(structural)
    )
    enriched.update(build_structural_metadata_for_dataset(structural))
    return enriched


def build_structural_metadata_for_dataset(
    structural: StructuralMetadata,
) -> dict[str, Any]:
    """Return the structural fields that are useful in the enriched dataset."""
    data = structural.model_dump(mode="json")
    return {
        field: _normalize_dataset_value(
            field=field,
            value=data.get(field),
            string_fields=STRING_DATASET_STRUCTURAL_FIELDS,
        )
        for field in DATASET_STRUCTURAL_FIELDS
    }


def build_structural_evidence_for_difficulty(
    structural: StructuralMetadata,
) -> dict[str, Any]:
    """Return the structural signals used by difficulty metadata generation."""
    data = structural.model_dump(mode="json")
    return {field: data.get(field) for field in DIFFICULTY_STRUCTURAL_EVIDENCE_FIELDS}


def build_structural_report_metadata(
    structural: StructuralMetadata,
) -> dict[str, Any]:
    """Return parser/header details that should stay in report/debug outputs."""
    data = structural.model_dump(mode="json")
    return {field: data.get(field) for field in STRUCTURAL_REPORT_FIELDS}


def add_difficulty_metadata_to_dataset_row(
    row: dict[str, Any],
    *,
    metadata: DifficultyMetadata,
) -> dict[str, Any]:
    """Return a dataset row enriched with difficulty metadata."""
    enriched = dict(row)
    enriched.update(build_difficulty_metadata_for_dataset(metadata))
    return enriched


def build_difficulty_metadata_for_dataset(
    metadata: DifficultyMetadata,
) -> dict[str, Any]:
    """Return the difficulty fields stored in the final enriched dataset."""
    data = metadata.model_dump(mode="json")
    projected = {
        dataset_field: data.get(metadata_field)
        for dataset_field, metadata_field in DIFFICULTY_DATASET_FIELD_MAPPING.items()
    }
    projected["difficulty_score"] = metadata.score
    return projected


def build_difficulty_metadata_for_report(
    metadata: DifficultyMetadata,
    *,
    score_image_paths: list[str | Path],
) -> dict[str, Any]:
    """Return traceability details for the difficulty enrichment report."""
    return {
        "score_image_paths": [str(path) for path in score_image_paths],
        "difficulty_metadata": metadata.model_dump(mode="json"),
    }


def _normalize_dataset_value(
    *,
    field: str,
    value: Any,
    string_fields: tuple[str, ...],
) -> Any:
    if field in string_fields and value is None:
        return ""
    return value
