from typing import Any

from src.dataset_enrichment.domain.metadata.structural_metadata import StructuralMetadata
from src.dataset_enrichment.domain.review.structural_metadata_review import StructuralMetadataReview
from src.dataset_enrichment.repository.reviewer.structural_metadata_reviewer_interface import (
    StructuralMetadataReviewerInterface,
)
from src.dataset_enrichment.repository.structure_extractor_interface import (
    StructureExtractorInterface,
)


def build_validated_structural_metadata(
    *,
    leadsheet: str,
    structure_extractor: StructureExtractorInterface,
    structural_reviewer: StructuralMetadataReviewerInterface,
    max_iterations: int = 3,
) -> tuple[StructuralMetadata, StructuralMetadataReview, dict[str, Any]]:
    if max_iterations < 1:
        raise ValueError("max_iterations must be at least 1")

    structural = structure_extractor.extract(leadsheet)

    report: dict[str, Any] = {
        "initial_structural": structural.model_dump(mode="json"),
        "iterations": [],
    }

    for iteration in range(1, max_iterations + 1):
        review = structural_reviewer.review(
            leadsheet=leadsheet,
            structural=structural,
        )

        corrected_fields = review.corrected_fields

        corrected_structural = _apply_structural_corrections(
            structural=structural,
            corrected_fields=corrected_fields,
        )

        report["iterations"].append(
            {
                "iteration": iteration,
                "review": review.model_dump(mode="json"),
                "corrected_fields": corrected_fields,
                "structural_after_correction": corrected_structural.model_dump(
                    mode="json"
                ),
            }
        )

        structural = corrected_structural

        if not corrected_fields:
            break

    report["final_structural"] = structural.model_dump(mode="json")

    return structural, review, report


def _apply_structural_corrections(
    *,
    structural: StructuralMetadata,
    corrected_fields: dict[str, Any],
) -> StructuralMetadata:
    allowed_fields = set(StructuralMetadata.model_fields.keys())

    updates = {
        field: value
        for field, value in corrected_fields.items()
        if field in allowed_fields
    }

    if not updates:
        return structural

    return StructuralMetadata.model_validate(
        {
            **structural.model_dump(mode="python"),
            **updates,
        }
    )
