from dataclasses import dataclass
from typing import Any

from src.evaluation.domain.retrieval.ranking_metrics import RankingMetrics
from src.evaluation.domain.sample import Sample


@dataclass(frozen=True)
class RetrievalEvaluationResult:
    """Retrieval Evaluation Result for a single sample"""

    sample: Sample

    retrieved_ids: tuple[str, ...]
    retrieved_metrics: RankingMetrics

    reranked_ids: tuple[str, ...] | None = None
    reranked_metrics: RankingMetrics | None = None

    retrieval_ms: float | None = None
    reranking_ms: float | None = None
    total_ms: float | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "sample": self.sample.as_dict(),
            "retrieved_ids": list(self.retrieved_ids),
            "retrieved_metrics": self.retrieved_metrics.as_dict(),
            "reranked_ids": list(self.reranked_ids) if self.reranked_ids else None,
            "reranked_metrics": (
                self.reranked_metrics.as_dict()
                if self.reranked_metrics is not None
                else None
            ),
            "retrieval_ms": self.retrieval_ms,
            "reranking_ms": self.reranking_ms,
            "total_ms": self.total_ms,
        }