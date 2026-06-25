from abc import ABC, abstractmethod

from src.rag_system.generation.domain.context import Context
from src.evaluation.domain.rag.judge_scores import JudgeScores
from src.evaluation.domain.sample import Sample


class LLMJudgeInterface(ABC):
    @abstractmethod
    def evaluate(
        self, sample: Sample, retrieved_context: Context, generated_answer: str
    ) -> JudgeScores:
        raise NotImplementedError

    @abstractmethod
    def judge_name(self) -> str:
        raise NotImplementedError
