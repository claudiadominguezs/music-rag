from dataclasses import dataclass

from src.rag_system.generation.domain.context import Context
from src.evaluation.domain.rag.judge_scores import JudgeScores
from src.evaluation.domain.sample import Sample


@dataclass(frozen=True)
class GenerationEvaluationCase:
    sample: Sample
    retrieved_context: Context
    generated_answer: str
    judge_scores: JudgeScores
