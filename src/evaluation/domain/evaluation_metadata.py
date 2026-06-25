from dataclasses import dataclass, field
from typing import Any


@dataclass
class EvaluationMetadata:
    search_type: str | None = None
    reranker_name: str | None = None
    generator_name: str | None = None
    judge_name: str | None = None
    retrieval_size: int | None = None
    reranked_size: int | None = None
    experiment_name: str | None = None
    extra: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return {
            "search_type": self.search_type,
            "reranker_name": self.reranker_name,
            "generator_name": self.generator_name,
            "judge_name": self.judge_name,
            "retrieval_size": self.retrieval_size,
            "reranked_size": self.reranked_size,
            "experiment_name": self.experiment_name,
            "extra": self.extra,
        }
