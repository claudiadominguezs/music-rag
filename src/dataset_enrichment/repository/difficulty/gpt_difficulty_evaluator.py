import base64
from pathlib import Path
from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.runnables import RunnableLambda
from langchain_openai import ChatOpenAI

from src.dataset_enrichment.domain.metadata.difficulty_metadata import DifficultyMetadata
from src.dataset_enrichment.domain.metadata.difficulty_evidence import DifficultyEvidence
from src.dataset_enrichment.repository.difficulty.difficulty_prompt import DIFFICULTY_PROMPT
from src.dataset_enrichment.repository.difficulty.difficulty_evaluator_interface import (
    DifficultyAssessorInterface,
)


class GPTDifficultyEvaluator(DifficultyAssessorInterface):
    """Assesses leadsheet difficulty using structural metadata and rendered score pages."""

    def __init__(
        self,
        model_name: str,
        prompt: str = DIFFICULTY_PROMPT,
        temperature: float = 0.0,
        request_timeout: int = 30,
        image_detail: str = "high",
    ) -> None:
        self.image_detail = image_detail
        self._model = self._init_model(
            model_name=model_name,
            temperature=temperature,
            request_timeout=request_timeout,
        )
        self._chain = self._build_chain(prompt)

    def assess(
        self,
        *,
        evidence: DifficultyEvidence,
        score_image_paths: list[str | Path],
    ) -> DifficultyMetadata:
        result = self._chain.invoke(
            {
                "evidence": evidence,
                "score_image_paths": score_image_paths,
            }
        )

        return self._parse_result(result)

    def _build_chain(self, prompt: str) -> RunnableLambda:
        structured_model = self._model.with_structured_output(
            DifficultyMetadata,
            method="json_schema",
            strict=True,
        )

        def invoke_model(inputs: dict[str, Any]) -> Any:
            evidence = inputs["evidence"]
            score_image_paths = inputs["score_image_paths"]
            content: list[dict[str, Any]] = [
                {
                    "type": "text",
                    "text": f"DIFFICULTY_EVIDENCE:\n{evidence.compact_json()}",
                }
            ]

            for index, image_path in enumerate(score_image_paths, start=1):
                content.append(
                    {
                        "type": "text",
                        "text": f"Rendered score page {index} of {len(score_image_paths)}:",
                    }
                )
                content.append(
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": self._image_to_data_url(image_path),
                            "detail": self.image_detail,
                        },
                    }
                )

            return structured_model.invoke(
                [
                    SystemMessage(content=prompt),
                    HumanMessage(content=content),
                ]
            )

        return RunnableLambda(invoke_model)

    @staticmethod
    def _init_model(
        model_name: str,
        temperature: float,
        request_timeout: int
    ) -> BaseChatModel:
        return ChatOpenAI(
            model=model_name,
            temperature=temperature,
            timeout=request_timeout,
        )

    @staticmethod
    def _parse_result(result: Any) -> DifficultyMetadata:
        if isinstance(result, DifficultyMetadata):
            return result

        if isinstance(result, dict):
            return DifficultyMetadata.model_validate(result)

        raise TypeError(
            f"Expected DifficultyMetadata or dict, got {type(result).__name__}"
        )

    @staticmethod
    def _image_to_data_url(image_path: str | Path) -> str:
        path = Path(image_path)

        if not path.exists():
            raise FileNotFoundError(f"Image not found: {path}")

        suffix = path.suffix.lower()

        if suffix == ".png":
            mime_type = "image/png"
        elif suffix in {".jpg", ".jpeg"}:
            mime_type = "image/jpeg"
        elif suffix == ".webp":
            mime_type = "image/webp"
        else:
            raise ValueError(f"Unsupported image format: {suffix}")

        encoded = base64.b64encode(path.read_bytes()).decode("utf-8")
        return f"data:{mime_type};base64,{encoded}"
