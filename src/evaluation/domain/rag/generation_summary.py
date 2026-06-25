from dataclasses import dataclass
from typing import Any

from src.evaluation.domain.evaluation_metadata import EvaluationMetadata
from src.evaluation.domain.rag.generation_evaluation_case import (
    GenerationEvaluationCase,
)


@dataclass(frozen=True)
class GenerationSummary:
    metadata: EvaluationMetadata
    total_cases: int
    average_faithfulness: float | None = None
    average_answer_relevance: float | None = None
    average_completeness: float | None = None
    average_fluency: float | None = None
    cases: tuple[GenerationEvaluationCase, ...] = ()
    by_language: dict[str, dict[str, Any]] | None = None
    by_query_type: dict[str, dict[str, Any]] | None = None
