from abc import ABC, abstractmethod

from src.dataset_enrichment.domain.metadata.structural_metadata import StructuralMetadata


class StructureExtractorInterface(ABC):
    @abstractmethod
    def extract(self, leadsheet: str) -> StructuralMetadata:
        raise NotImplementedError
