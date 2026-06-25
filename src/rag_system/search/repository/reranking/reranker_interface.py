from abc import ABC, abstractmethod
from typing import Sequence

from src.rag_system.search.domain.retrieved_sheet_music import RetrievedSheetMusic
from src.rag_system.search.domain.query import Query


class RerankerInterface(ABC):
    @abstractmethod
    def rerank(
        self,
        query: Query,
        candidates: Sequence[RetrievedSheetMusic],
        top_k: int,
    ) -> list[RetrievedSheetMusic]:
        raise NotImplementedError
