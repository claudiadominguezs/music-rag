from abc import ABC, abstractmethod
from pathlib import Path

from src.dataset_enrichment.domain.metadata.difficulty_metadata import DifficultyMetadata
from src.dataset_enrichment.domain.metadata.difficulty_evidence import DifficultyEvidence


class DifficultyAssessorInterface(ABC):
    @abstractmethod
    def assess(
        self,
        *,
        evidence: DifficultyEvidence,
        score_image_paths: list[str | Path],
    ) -> DifficultyMetadata:
        raise NotImplementedError()
