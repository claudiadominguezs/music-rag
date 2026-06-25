from pathlib import Path
from typing import Any

from src.dataset_enrichment.application.enriched_dataset_schema import (
    build_structural_evidence_for_difficulty,
)
from src.dataset_enrichment.domain.metadata.difficulty_metadata import DifficultyMetadata
from src.dataset_enrichment.domain.metadata.difficulty_evidence import DifficultyEvidence
from src.dataset_enrichment.domain.metadata.structural_metadata import StructuralMetadata
from src.dataset_enrichment.repository.difficulty.difficulty_evaluator_interface import (
    DifficultyAssessorInterface,
)


def build_difficulty_evidence(
    row: dict[str, Any],
    *,
    structural: StructuralMetadata,
) -> DifficultyEvidence:
    structural_for_difficulty = build_structural_evidence_for_difficulty(structural)

    return DifficultyEvidence(
        title=str(row.get("title", "") or ""),
        artists=row.get("artists") or [],
        genre=str(row.get("genre", "") or ""),
        description=str(row.get("description", "") or ""),
        analysis=str(row.get("analysis", "") or ""),
        structural=structural_for_difficulty,
    )


def assess_difficulty_for_row(
    row: dict[str, Any],
    *,
    structural: StructuralMetadata,
    score_image_paths: list[str | Path],
    difficulty_assessor: DifficultyAssessorInterface,
) -> DifficultyMetadata:
    evidence = build_difficulty_evidence(row, structural=structural)
    return difficulty_assessor.assess(
        evidence=evidence,
        score_image_paths=score_image_paths,
    )

