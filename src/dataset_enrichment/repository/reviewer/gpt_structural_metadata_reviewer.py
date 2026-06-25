from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import Runnable
from langchain_openai import ChatOpenAI

from src.dataset_enrichment.domain.metadata.structural_metadata import StructuralMetadata
from src.dataset_enrichment.domain.review.structural_metadata_review import (
    StructuralMetadataReview,
)
from src.dataset_enrichment.repository.reviewer.structural_metadata_review_prompt import (
    STRUCTURAL_METADATA_REVIEW_PROMPT,
)
from src.dataset_enrichment.repository.reviewer.structural_metadata_reviewer_interface import (
    StructuralMetadataReviewerInterface,
)


class GPTStructuralMetadataReviewer(StructuralMetadataReviewerInterface):
    def __init__(
        self,
        model_name: str = "gpt-4.1-mini",
        prompt: str = STRUCTURAL_METADATA_REVIEW_PROMPT,
        temperature: float = 0.0,
        request_timeout: int = 30,
    ) -> None:
        self._model = self._init_model(
            model_name=model_name,
            temperature=temperature,
            request_timeout=request_timeout,
        )
        self._chain = self._build_chain(prompt)

    def review(
        self,
        *,
        leadsheet: str,
        structural: StructuralMetadata,
    ) -> StructuralMetadataReview:
        result = self._chain.invoke(
            {
                "leadsheet": leadsheet,
                "structural_json": structural.model_dump_json(indent=2),
            }
        )
        return self._parse_result(result)

    def _build_chain(self, prompt: str) -> Runnable:
        chat_prompt = ChatPromptTemplate.from_messages(
            [
                ("system", prompt),
                (
                    "human",
                    "<ABC_LEADSHEET>\n"
                    "{leadsheet}\n"
                    "</ABC_LEADSHEET>\n\n"
                    "<STRUCTURAL_METADATA>\n"
                    "{structural_json}\n"
                    "</STRUCTURAL_METADATA>",
                ),
            ]
        )
        structured_model = self._model.with_structured_output(
            StructuralMetadataReview,
            method="function_calling",
        )

        return chat_prompt | structured_model

    @staticmethod
    def _init_model(
        model_name: str,
        temperature: float,
        request_timeout: int,
    ) -> BaseChatModel:
        return ChatOpenAI(
            model=model_name,
            temperature=temperature,
            timeout=request_timeout,
        )

    @staticmethod
    def _parse_result(result: Any) -> StructuralMetadataReview:
        if isinstance(result, StructuralMetadataReview):
            return result

        if isinstance(result, dict):
            return StructuralMetadataReview.model_validate(result)

        raise TypeError(
            f"Expected StructuralMetadataReview or dict, got {type(result).__name__}"
        )
