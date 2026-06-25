from dataclasses import dataclass
from typing import Any

from src.evaluation.domain.evaluation_metadata import EvaluationMetadata
from src.evaluation.domain.retrieval.ranking_metrics import RankingMetrics
from src.evaluation.domain.retrieval.retrieval_evaluation_result import (
    RetrievalEvaluationResult,
)


@dataclass(frozen=True)
class RetrievalSummary:
    """Summary of a complete retrieval evaluation result"""

    metadata: EvaluationMetadata
    total_queries: int

    retrieved_average: RankingMetrics
    reranked_average: RankingMetrics | None

    results: tuple[RetrievalEvaluationResult, ...]

    by_query_type: dict[str, dict[str, Any]] | None = None
    by_language: dict[str, dict[str, Any]] | None = None

    average_retrieval_ms: float | None = None
    average_reranking_ms: float | None = None
    average_total_ms: float | None = None

    def as_dict(self, *, include_results: bool = False) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "metadata": self.metadata.as_dict(),
            "total_queries": self.total_queries,
            "retrieved_average": self.retrieved_average.as_dict(),
            "reranked_average": (
                self.reranked_average.as_dict()
                if self.reranked_average is not None
                else None
            ),
            "by_query_type": self.by_query_type or {},
            "by_language": self.by_language or {},
            "average_retrieval_ms": self.average_retrieval_ms,
            "average_reranking_ms": self.average_reranking_ms,
            "average_total_ms": self.average_total_ms,
        }

        if include_results:
            payload["results"] = [result.as_dict() for result in self.results]

        return payload
