from abc import ABC, abstractmethod
from typing import Iterable


from src.rag_system.search.domain.query import Query
from src.rag_system.search.domain.retrieved_sheet_music import RetrievedSheetMusic
from src.rag_system.search.domain.search_filters import SearchFilters
from src.rag_system.search.domain.sheet_music import SheetMusic
from src.rag_system.search.repository.elastic.repository.elastic_queries import DenseConfig, TextSearchMode
from src.rag_system.search.repository.embedders.embedder_mixto import EmbedderMixto
from src.rag_system.search.repository.embedders.musical_embedder import MusicalEmbedder


class SheetMusicRepositoryInterface(ABC):

    @abstractmethod
    def bulk_upsert(
        self,
        *,
        documents: Iterable[SheetMusic],
        text_embedder: EmbedderMixto | None = None,
        music_embedder: MusicalEmbedder | None = None,
        include_semantic_field: bool = True,
    ) -> int:
        raise NotImplementedError

    @abstractmethod
    def delete(self, document_id: str) -> None:
        raise NotImplementedError

    @abstractmethod
    def get_by_id(self, document_id: str) -> RetrievedSheetMusic | None:
        raise NotImplementedError

    @abstractmethod
    def search(
        self,
        query: Query,
        *,
        size: int = 10,
        modes: tuple[TextSearchMode | str, ...] = (
            TextSearchMode.LEXICAL,
            TextSearchMode.SEMANTIC,
        ),
        dense_configs: tuple[DenseConfig, ...] = (),
        filters: SearchFilters | None = None,
        k: int = 10,
        num_candidates: int = 100,
        rank_window_size: int = 50,
    ) -> list[RetrievedSheetMusic]:
        raise NotImplementedError
