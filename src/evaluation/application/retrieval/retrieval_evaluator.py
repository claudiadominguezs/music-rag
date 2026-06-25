from collections.abc import Collection, Sequence
from time import perf_counter
from typing import Iterable, Any

from src.rag_system.search.application.retriever import Retriever
from src.rag_system.search.domain.query import Query
from src.rag_system.search.domain.retrieved_sheet_music import RetrievedSheetMusic
from src.rag_system.search.domain.search_filters import SearchFilters
from src.rag_system.search.repository.elastic.repository.elastic_queries import DenseConfig, TextSearchMode
from src.evaluation.application.retrieval.metrics import (
    hit_rate_at_k,
    precision_at_k,
    recall_at_k,
    reciprocal_rank_at_k,
    ndcg_at_k,
)
from src.evaluation.domain.evaluation_metadata import EvaluationMetadata
from src.evaluation.domain.retrieval.ranking_metrics import RankingMetrics
from src.evaluation.domain.retrieval.retrieval_evaluation_config import (
    RetrievalEvaluationConfig,
)
from src.evaluation.domain.retrieval.retrieval_evaluation_result import (
    RetrievalEvaluationResult,
)

from src.evaluation.domain.retrieval.retrieval_summary import RetrievalSummary
from src.evaluation.domain.sample import Sample
from src.rag_system.search.repository.query_processing.search_filters_extractor_interface import (
    SearchFiltersExtractorInterface,
)
from src.rag_system.search.repository.query_processing.query_rewriter_interface import QueryRewriterInterface


class RetrievalEvaluator:
    def __init__(
        self,
        retriever: Retriever,
        filter_extractor: SearchFiltersExtractorInterface | None = None,
        query_rewriter: QueryRewriterInterface | None = None,
    ) -> None:
        self._retriever = retriever
        self._filter_extractor = filter_extractor
        self._query_rewriter = query_rewriter
        self._filter_cache: dict[str, SearchFilters] = {}
        self._query_rewrite_cache: dict[str, Query] = {}

    def evaluate(
        self,
        samples: Sequence[Sample],
        retrieval_size: int = 10,
        rerank_top_k: int = 5,
        modes: tuple[TextSearchMode | str, ...] = (
            TextSearchMode.LEXICAL,
            TextSearchMode.SEMANTIC,
        ),
        k: int = 10,
        num_candidates: int = 100,
        rank_window_size: int = 50,
        filters: SearchFilters | None = None,
        dense_configs: tuple[DenseConfig, ...] = (),
        use_query_filters: bool = False,
        use_query_rewriter: bool = False,
        experiment_name: str | None = None,
    ) -> RetrievalSummary:
        config = RetrievalEvaluationConfig(
            name=experiment_name or "retrieval_evaluation",
            modes=modes,
            retrieval_size=retrieval_size,
            rerank_top_k=rerank_top_k,
            k=k,
            num_candidates=num_candidates,
            rank_window_size=rank_window_size,
            filters=filters,
            dense_configs=dense_configs,
            use_query_filters=use_query_filters,
            use_query_rewriter=use_query_rewriter,
        )

        return self.evaluate_config(samples=samples, config=config)

    def evaluate_config(
        self,
        samples: Sequence[Sample],
        config: RetrievalEvaluationConfig,
    ) -> RetrievalSummary:

        results = tuple(
            self._evaluate_sample(
                sample=sample,
                config=config,
                modes=config.modes,
            )
            for sample in samples
            if sample.supports_retrieval_evaluation()
        )

        return RetrievalSummary(
            metadata=EvaluationMetadata(
                experiment_name=config.experiment_name,
                search_type=config.search_type,
                reranker_name=(
                    self._get_reranker_name() if config.uses_reranking else None
                ),
                retrieval_size=config.retrieval_size,
                reranked_size=config.rerank_top_k if config.uses_reranking else None,
                extra=config.as_metadata_extra(),
            ),
            total_queries=len(results),
            retrieved_average=self._average_metrics(
                result.retrieved_metrics for result in results
            ),
            reranked_average=self._average_optional_metrics(
                result.reranked_metrics for result in results
            ),
            results=results,
            by_query_type=self._build_group_summary(results, field_name="query_type"),
            by_language=self._build_group_summary(results, field_name="language"),
            average_retrieval_ms=self._average_optional_float(
                result.retrieval_ms for result in results
            ),
            average_reranking_ms=self._average_optional_float(
                result.reranking_ms for result in results
            ),
            average_total_ms=self._average_optional_float(
                result.total_ms for result in results
            ),
        )

    def compare(
        self,
        samples: Sequence[Sample],
        configs: Sequence[RetrievalEvaluationConfig],
    ) -> tuple[RetrievalSummary, ...]:
        return tuple(
            self.evaluate_config(samples=samples, config=config) for config in configs
        )

    def preload_query_filters(self, samples: Sequence[Sample]) -> int:
        if self._filter_extractor is None:
            raise ValueError(
                "preload_query_filters requires a filter_extractor in RetrievalEvaluator."
            )

        loaded = 0
        for sample in samples:
            if not sample.supports_retrieval_evaluation():
                continue

            query = Query(value=sample.query)
            if query.value in self._filter_cache:
                continue

            self._filter_cache[query.value] = self._filter_extractor.extract(query)
            loaded += 1

        return loaded

    def preload_query_rewrites(self, samples: Sequence[Sample]) -> int:
        if self._query_rewriter is None:
            raise ValueError(
                "preload_query_rewrites requires a query_rewriter in RetrievalEvaluator."
            )

        loaded = 0
        for sample in samples:
            if not sample.supports_retrieval_evaluation():
                continue

            query = Query(value=sample.query)
            if query.value in self._query_rewrite_cache:
                continue

            self._query_rewrite_cache[query.value] = self._query_rewriter.rewrite(query)
            loaded += 1

        return loaded

    def load_query_filter_cache(self, cache: dict[str, SearchFilters]) -> int:
        loaded = 0
        for query_text, filters in cache.items():
            if query_text in self._filter_cache:
                continue
            self._filter_cache[query_text] = filters
            loaded += 1
        return loaded

    def dump_query_filter_cache(self) -> dict[str, dict[str, Any]]:
        return {
            query_text: filters.model_dump(mode="json")
            for query_text, filters in self._filter_cache.items()
        }

    def load_query_rewrite_cache(self, cache: dict[str, Query]) -> int:
        loaded = 0
        for query_text, rewritten_query in cache.items():
            if query_text in self._query_rewrite_cache:
                continue
            self._query_rewrite_cache[query_text] = rewritten_query
            loaded += 1
        return loaded

    def dump_query_rewrite_cache(self) -> dict[str, str]:
        return {
            query_text: rewritten_query.value
            for query_text, rewritten_query in self._query_rewrite_cache.items()
        }

    def _evaluate_sample(
        self,
        sample: Sample,
        config: RetrievalEvaluationConfig,
        modes: tuple[TextSearchMode | str, ...],
    ) -> RetrievalEvaluationResult:

        started_at = perf_counter()

        query = Query(value=sample.query)
        filters = self._resolve_filters(query=query, config=config)
        retrieval_query = self._resolve_retrieval_query(query=query, config=config)

        outcome = self._retriever.run(
            query=retrieval_query,
            retrieval_size=config.retrieval_size,
            rerank_top_k=config.rerank_top_k,
            modes=modes,
            filters=filters,
            dense_configs=config.dense_configs,
            k=config.k,
            num_candidates=config.num_candidates,
            rank_window_size=config.rank_window_size,
        )

        total_ms = (perf_counter() - started_at) * 1000

        retrieved_metrics = self._build_ranking_metrics(
            results=outcome.retrieved,
            relevant_ids=sample.relevant_ids,
            metric_k=config.retrieval_size,
        )

        reranked_ids = None
        reranked_metrics = None
        if config.uses_reranking:
            reranked_ids = tuple(item.document_id for item in outcome.reranked)
            reranked_metrics = self._build_ranking_metrics(
                results=outcome.reranked,
                relevant_ids=sample.relevant_ids,
                metric_k=config.rerank_top_k or 0,
            )

        return RetrievalEvaluationResult(
            sample=sample,
            retrieved_ids=tuple(item.document_id for item in outcome.retrieved),
            retrieved_metrics=retrieved_metrics,
            reranked_ids=reranked_ids,
            reranked_metrics=reranked_metrics,
            retrieval_ms=getattr(outcome, "retrieval_ms", None),
            reranking_ms=getattr(outcome, "reranking_ms", None),
            total_ms=round(total_ms, 2),
        )

    def _resolve_filters(
        self,
        *,
        query: Query,
        config: RetrievalEvaluationConfig,
    ) -> SearchFilters | None:
        if not config.use_query_filters:
            return config.filters

        if self._filter_extractor is None:
            raise ValueError(
                "RetrievalEvaluationConfig.use_query_filters=True requires "
                "a filter_extractor in RetrievalEvaluator."
            )

        if query.value not in self._filter_cache:
            self._filter_cache[query.value] = self._filter_extractor.extract(query)

        extracted_filters = self._filter_cache[query.value]
        if extracted_filters.is_empty():
            return config.filters
        return extracted_filters

    def _resolve_retrieval_query(
        self,
        *,
        query: Query,
        config: RetrievalEvaluationConfig,
    ) -> Query:
        if not config.use_query_rewriter:
            return query

        if self._query_rewriter is None:
            raise ValueError(
                "RetrievalEvaluationConfig.use_query_rewriter=True requires "
                "a query_rewriter in RetrievalEvaluator."
            )

        if query.value not in self._query_rewrite_cache:
            self._query_rewrite_cache[query.value] = self._query_rewriter.rewrite(query)

        return self._query_rewrite_cache[query.value]

    @staticmethod
    def _to_search_type(mode: TextSearchMode | str) -> str:
        return mode.value if isinstance(mode, TextSearchMode) else mode

    def _get_reranker_name(self) -> str | None:
        reranker = getattr(self._retriever, "reranker", None)

        if reranker is None:
            reranker = getattr(self._retriever, "_reranker", None)

        if reranker is None:
            return None

        return reranker.__class__.__name__

    @staticmethod
    def _build_ranking_metrics(
        results: Sequence[RetrievedSheetMusic],
        relevant_ids: Collection[str],
        metric_k: int,
    ) -> RankingMetrics:
        return RankingMetrics(
            hit_rate_at_k=hit_rate_at_k(results, relevant_ids, metric_k),
            precision_at_k=precision_at_k(results, relevant_ids, metric_k),
            recall_at_k=recall_at_k(results, relevant_ids, metric_k),
            reciprocal_rank_at_k=reciprocal_rank_at_k(results, relevant_ids),
            ndcg_at_k=ndcg_at_k(results, relevant_ids, metric_k),
        )

    @staticmethod
    def _average_metrics(
        metrics_iterable: Iterable[RankingMetrics],
    ) -> RankingMetrics:
        metrics_list = tuple(metrics_iterable)

        if not metrics_list:
            return RankingMetrics(
                hit_rate_at_k=0.0,
                precision_at_k=0.0,
                recall_at_k=0.0,
                reciprocal_rank_at_k=0.0,
                ndcg_at_k=0.0,
            )

        total = float(len(metrics_list))
        return RankingMetrics(
            hit_rate_at_k=sum(item.hit_rate_at_k for item in metrics_list) / total,
            precision_at_k=sum(item.precision_at_k for item in metrics_list) / total,
            recall_at_k=sum(item.recall_at_k for item in metrics_list) / total,
            reciprocal_rank_at_k=sum(item.reciprocal_rank_at_k for item in metrics_list)
            / total,
            ndcg_at_k=sum(item.ndcg_at_k for item in metrics_list) / total,
        )

    @classmethod
    def _average_optional_metrics(
        cls,
        metrics_iterable: Iterable[RankingMetrics | None],
    ) -> RankingMetrics | None:
        metrics_list = tuple(
            metric for metric in metrics_iterable if metric is not None
        )

        if not metrics_list:
            return None

        return cls._average_metrics(metrics_list)

    @staticmethod
    def _average_optional_float(
        values: Iterable[float | None],
    ) -> float | None:
        clean_values = tuple(value for value in values if value is not None)

        if not clean_values:
            return None

        return round(sum(clean_values) / len(clean_values), 2)

    @classmethod
    def _build_group_summary(
        cls,
        results: Sequence[RetrievalEvaluationResult],
        *,
        field_name: str,
    ) -> dict[str, dict[str, Any]]:
        grouped: dict[str, list[RetrievalEvaluationResult]] = {}

        for result in results:
            group_value = getattr(result.sample, field_name, None)

            if group_value is None:
                group_value = "unknown"
            elif hasattr(group_value, "value"):
                group_value = group_value.value
            else:
                group_value = str(group_value)

            grouped.setdefault(group_value, []).append(result)

        summary: dict[str, dict[str, Any]] = {}

        for group_value, query_results in grouped.items():
            reranked_average = cls._average_optional_metrics(
                result.reranked_metrics for result in query_results
            )
            summary[group_value] = {
                "total_queries": len(query_results),
                "retrieved_average": cls._average_metrics(
                    result.retrieved_metrics for result in query_results
                ).as_dict(),
                "reranked_average": (
                    reranked_average.as_dict() if reranked_average is not None else None
                ),
                "average_retrieval_ms": cls._average_optional_float(
                    result.retrieval_ms for result in query_results
                ),
                "average_reranking_ms": cls._average_optional_float(
                    result.reranking_ms for result in query_results
                ),
                "average_total_ms": cls._average_optional_float(
                    result.total_ms for result in query_results
                ),
            }

        return summary
