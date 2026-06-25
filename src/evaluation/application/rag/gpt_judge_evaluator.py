import json

from langchain_core.language_models import BaseChatModel
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import Runnable
from langchain_openai import ChatOpenAI

from src.rag_system.generation.domain.context import Context
from src.evaluation.application.rag.llm_judge_interface import (
    LLMJudgeInterface,
)
from src.evaluation.domain.rag.judge_scores import JudgeScores
from src.evaluation.domain.sample import Sample
from src.rag_system.generation.application.rag_context_prompt_builder import build_rag_context_prompt


class GPTJudgeEvaluator(LLMJudgeInterface):
    def __init__(
        self,
        model_name: str,
        system_prompt: str,
        temperature: float = 0,
        request_timeout: int = 30,
    ) -> None:
        self.model_name = model_name
        self._model = self._init_model(model_name, temperature, request_timeout)
        self._base_chain = self._build_chain(system_prompt)

    def evaluate(
        self, sample: Sample, retrieved_context: Context, generated_answer: str
    ) -> JudgeScores:
        prompt_inputs = {
            "query": sample.query,
            "context": build_rag_context_prompt(retrieved_context),
            "reference_answer": sample.reference_answer or "",
            "generated_answer": generated_answer,
        }
        result = self._base_chain.invoke(prompt_inputs)
        return self._parse_result(result)

    def judge_name(self) -> str:
        return self.model_name

    @staticmethod
    def _init_model(
        model_name: str, temperature: float, request_timeout: int
    ) -> BaseChatModel:
        return ChatOpenAI(
            model=model_name, temperature=temperature, timeout=request_timeout
        )

    def _build_chain(self, system_prompt: str) -> Runnable:
        prompt_template = ChatPromptTemplate.from_messages(
            [
                ("system", system_prompt),
                (
                    "human",
                    "<QUERY>{query}</QUERY><CONTEXT>{context}</CONTEXT>"
                    "<EXPECTED_ANSWER>{reference_answer}</EXPECTED_ANSWER>"
                    "<MODEL_ANSWER>{generated_answer}</MODEL_ANSWER>",
                ),
            ]
        )
        return prompt_template | self._model | StrOutputParser()

    @staticmethod
    def _parse_result(raw: str) -> JudgeScores:
        try:
            parsed = json.loads(raw)
            return JudgeScores(
                faithfulness=float(parsed.get("faithfulness", 0)),
                answer_relevance=float(parsed.get("answer_relevance", 0)),
                completeness=float(parsed.get("completeness", 0)),
                fluency=float(parsed.get("fluency", 0)),
                justification=parsed.get("justifications", {}),
            )
        except json.JSONDecodeError as exc:
            print(f"Judge failed to parse JSON: {exc}")
        except (TypeError, ValueError) as exc:
            print(f"Judge found unexpected values in JSON: {exc}")

        return JudgeScores()
