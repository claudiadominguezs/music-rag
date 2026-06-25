from src.rag_system.search.domain.retriever_outcome import RetrieverOutcome
from src.rag_system.search.domain.query import Query
from src.rag_system.search.domain.search_filters import SearchFilters
from src.rag_system.search.repository.elastic.repository import SheetMusicRepositoryInterface
from src.rag_system.search.repository.elastic.repository.elastic_queries import DenseConfig, TextSearchMode
from src.rag_system.search.repository.reranking.reranker_interface import RerankerInterface


class Retriever:
    def __init__(
        self,
        repository: SheetMusicRepositoryInterface,
        reranker: RerankerInterface,
    ) -> None:
        self._repository = repository
        self._reranker = reranker

    def run(
        self,
        query: Query,
        retrieval_size: int,
        rerank_top_k: int,
        modes: tuple[TextSearchMode | str, ...] = (
            TextSearchMode.LEXICAL,
            TextSearchMode.SEMANTIC,
        ),
        dense_configs: tuple[DenseConfig, ...] = (),
        filters: SearchFilters | None = None,
        k: int = 10,
        num_candidates: int = 100,
        rank_window_size: int = 50,
    ) -> RetrieverOutcome:
        self._validate_sizes(
            retrieval_size=retrieval_size,
            rerank_top_k=rerank_top_k,
        )

        retrieved = self._repository.search(
            query=query,
            size=retrieval_size,
            modes=modes,
            dense_configs=dense_configs,
            filters=filters,
            k=k,
            num_candidates=num_candidates,
            rank_window_size=rank_window_size,
        )

        reranked = self._reranker.rerank(
            query=query,
            candidates=retrieved,
            top_k=rerank_top_k,
        )
        return RetrieverOutcome(
            retrieved=retrieved,
            reranked=reranked,
        )

    @staticmethod
    def _validate_sizes(retrieval_size: int, rerank_top_k: int) -> None:
        if retrieval_size <= 0:
            raise ValueError("retrieval_size must be greater than 0.")
        if rerank_top_k <= 0:
            raise ValueError("rerank_top_k must be greater than 0.")
        if rerank_top_k > retrieval_size:
            raise ValueError("rerank_top_k cannot be greater than retrieval_size.")

    @property
    def reranker_name(self) -> str:
        return self._reranker.__class__.__name__
