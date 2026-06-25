from typing import Sequence

from src.rag_system.generation.application.rag_pipeline import SheetMusicRAGPipeline
from src.rag_system.search.domain.query import Query
from src.rag_system.search.domain.search_filters import SearchFilters
from src.rag_system.search.repository.elastic.repository.elastic_queries import DenseConfig, TextSearchMode
from src.evaluation.application.rag.llm_judge_interface import LLMJudgeInterface
from src.evaluation.domain.evaluation_metadata import EvaluationMetadata
from src.evaluation.domain.rag.generation_evaluation_case import (
    GenerationEvaluationCase,
)
from src.evaluation.domain.rag.generation_summary import GenerationSummary
from src.evaluation.domain.sample import Sample
from src.rag_system.search.repository.query_processing.search_filters_extractor_interface import (
    SearchFiltersExtractorInterface,
)


class GenerationEvaluator:
    def __init__(
        self,
        rag_pipeline: SheetMusicRAGPipeline,
        judge: LLMJudgeInterface,
        filter_extractor: SearchFiltersExtractorInterface | None = None,
    ) -> None:
        self._rag_pipeline = rag_pipeline
        self._judge = judge
        self._filter_extractor = filter_extractor
        self._filter_cache: dict[str, SearchFilters] = {}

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
        experiment_name: str | None = None,
    ) -> GenerationSummary:
        search_types = [self._to_search_type(mode) for mode in modes]
        search_types.extend(dense_config.name for dense_config in dense_configs)
        if use_query_filters:
            search_types.append("filters")
        uses_query_rewriter = self._uses_query_rewriter()
        if uses_query_rewriter:
            search_types.append("query_rewrite")
        supported_samples = [
            sample for sample in samples if sample.supports_generation_evaluation()
        ]

        cases: list[GenerationEvaluationCase] = []

        for sample in supported_samples:
            query = Query(value=sample.query)
            resolved_filters = self._resolve_filters(
                query=query,
                static_filters=filters,
                use_query_filters=use_query_filters,
            )

            retrieved_context = self._rag_pipeline.prepare_context(
                query=query,
                retrieval_size=retrieval_size,
                rerank_top_k=rerank_top_k,
                modes=modes,
                filters=resolved_filters,
                dense_configs=dense_configs,
                k=k,
                num_candidates=num_candidates,
                rank_window_size=rank_window_size,
            )

            answer = self._rag_pipeline.generate_answer(
                query=query,
                context=retrieved_context,
            )

            generated_answer = answer.text

            judge_scores = self._judge.evaluate(
                sample=sample,
                retrieved_context=retrieved_context,
                generated_answer=generated_answer,
            )

            cases.append(
                GenerationEvaluationCase(
                    sample=sample,
                    retrieved_context=retrieved_context,
                    generated_answer=generated_answer,
                    judge_scores=judge_scores,
                )
            )

        average_scores = self._build_average_scores(cases)

        return GenerationSummary(
            metadata=EvaluationMetadata(
                experiment_name=experiment_name or "+".join(search_types),
                search_type="+".join(search_types),
                reranker_name=(self._get_reranker_name() if rerank_top_k > 0 else None),
                generator_name=self._get_generator_name(),
                judge_name=self._judge.judge_name(),
                retrieval_size=retrieval_size,
                reranked_size=rerank_top_k if rerank_top_k > 0 else None,
                extra={
                    "k": k,
                    "num_candidates": num_candidates,
                    "rank_window_size": rank_window_size,
                    "filters": filters.model_dump(mode="json") if filters else None,
                    "dense_configs": [
                        dense_config.name for dense_config in dense_configs
                    ],
                    "use_query_filters": use_query_filters,
                    "use_query_rewriter": uses_query_rewriter,
                    "uses_reranking": rerank_top_k > 0,
                },
            ),
            total_cases=len(cases),
            average_faithfulness=average_scores["faithfulness"],
            average_answer_relevance=average_scores["answer_relevance"],
            average_completeness=average_scores["completeness"],
            average_fluency=average_scores["fluency"],
            cases=tuple(cases),
            by_language=self._build_group_summary(cases, field_name="language"),
            by_query_type=self._build_group_summary(cases, field_name="query_type"),
        )

    def compare(
        self,
        samples: Sequence[Sample],
        configs: Sequence[dict],
    ) -> tuple[GenerationSummary, ...]:
        return tuple(self.evaluate(samples=samples, **config) for config in configs)

    def _get_reranker_name(self) -> str | None:
        retriever = getattr(self._rag_pipeline, "_retriever", None)

        if retriever is None:
            return None

        reranker = getattr(retriever, "reranker", None)

        if reranker is None:
            reranker = getattr(retriever, "_reranker", None)

        if reranker is None:
            return None

        return reranker.__class__.__name__

    def _get_generator_name(self) -> str | None:
        generator = getattr(self._rag_pipeline, "_response_generator", None)

        if generator is None:
            generator = getattr(self._rag_pipeline, "response_generator", None)

        if generator is None:
            return None

        return generator.__class__.__name__

    def _uses_query_rewriter(self) -> bool:
        return getattr(self._rag_pipeline, "_query_rewriter", None) is not None

    def _resolve_filters(
        self,
        *,
        query: Query,
        static_filters: SearchFilters | None,
        use_query_filters: bool,
    ) -> SearchFilters | None:
        if not use_query_filters:
            return static_filters

        if self._filter_extractor is None:
            raise ValueError(
                "GenerationEvaluator use_query_filters=True requires a filter_extractor."
            )

        if query.value not in self._filter_cache:
            self._filter_cache[query.value] = self._filter_extractor.extract(query)

        extracted_filters = self._filter_cache[query.value]
        if extracted_filters.is_empty():
            return static_filters
        return extracted_filters

    @staticmethod
    def _to_search_type(mode: TextSearchMode | str) -> str:
        return mode.value if isinstance(mode, TextSearchMode) else str(mode)

    @staticmethod
    def _build_average_scores(
        evaluation_cases: Sequence[GenerationEvaluationCase],
    ) -> dict[str, float | None]:
        return {
            "faithfulness": GenerationEvaluator._average_optional(
                case.judge_scores.faithfulness for case in evaluation_cases
            ),
            "answer_relevance": GenerationEvaluator._average_optional(
                case.judge_scores.answer_relevance for case in evaluation_cases
            ),
            "completeness": GenerationEvaluator._average_optional(
                case.judge_scores.completeness for case in evaluation_cases
            ),
            "fluency": GenerationEvaluator._average_optional(
                case.judge_scores.fluency for case in evaluation_cases
            ),
        }

    @staticmethod
    def _average_optional(values) -> float | None:
        filtered = [value for value in values if value is not None]

        if not filtered:
            return None

        return round(sum(filtered) / len(filtered), 4)

    @classmethod
    def _build_group_summary(
        cls,
        cases: Sequence[GenerationEvaluationCase],
        *,
        field_name: str,
    ) -> dict[str, dict[str, float | int | None]]:
        grouped: dict[str, list[GenerationEvaluationCase]] = {}
        for case in cases:
            group_value = getattr(case.sample, field_name, None) or "unknown"
            grouped.setdefault(str(group_value), []).append(case)

        summary: dict[str, dict[str, float | int | None]] = {}
        for group_value, group_cases in grouped.items():
            averages = cls._build_average_scores(group_cases)
            summary[group_value] = {
                "total_cases": len(group_cases),
                **averages,
            }
        return summary
