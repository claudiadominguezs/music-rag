from abc import ABC, abstractmethod

from src.dataset_enrichment.domain.metadata.structural_metadata import StructuralMetadata
from src.dataset_enrichment.domain.review.structural_metadata_review import (
    StructuralMetadataReview,
)


class StructuralMetadataReviewerInterface(ABC):
    @abstractmethod
    def review(
        self, *, leadsheet: str, structural: StructuralMetadata
    ) -> StructuralMetadataReview:
        raise NotImplementedError
