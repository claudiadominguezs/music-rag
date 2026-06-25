from dataclasses import dataclass

from src.rag_system.search.domain.search_filters import SearchFilters
from src.rag_system.search.repository.elastic.repository.elastic_queries import DenseConfig, TextSearchMode


@dataclass(frozen=True)
class RetrievalEvaluationConfig:
    name: str
    modes: tuple[TextSearchMode | str, ...]
    retrieval_size: int = 10
    rerank_top_k: int = 5
    k: int = 10
    num_candidates: int = 100
    rank_window_size: int = 50
    filters: SearchFilters | None = None
    dense_configs: tuple[DenseConfig, ...] = ()
    use_query_filters: bool = False
    use_query_rewriter: bool = False

    @property
    def experiment_name(self) -> str:
        return self.name

    @property
    def search_type(self) -> str:
        mode_names = [
            mode.value if isinstance(mode, TextSearchMode) else str(mode)
            for mode in self.modes
        ]
        mode_names.extend(dense_config.name for dense_config in self.dense_configs)
        if self.use_query_filters:
            mode_names.append("filters")
        if self.use_query_rewriter:
            mode_names.append("query_rewrite")
        return "+".join(mode_names)

    @property
    def uses_reranking(self) -> bool:
        return self.rerank_top_k > 0

    def as_metadata_extra(self) -> dict[str, object]:
        return {
            "k": self.k,
            "num_candidates": self.num_candidates,
            "rank_window_size": self.rank_window_size,
            "filters": self.filters.model_dump(mode="json") if self.filters else None,
            "dense_configs": [
                dense_config.name for dense_config in self.dense_configs
            ],
            "use_query_filters": self.use_query_filters,
            "use_query_rewriter": self.use_query_rewriter,
            "uses_reranking": self.uses_reranking,
        }
