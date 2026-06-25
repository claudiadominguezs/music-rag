from __future__ import annotations

from dataclasses import replace
from typing import Sequence

from langchain_core.language_models import BaseChatModel
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import Runnable
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, ConfigDict, Field

from src.rag_system.search.domain.query import Query
from src.rag_system.search.domain.retrieved_sheet_music import RetrievedSheetMusic
from src.rag_system.search.repository.elastic.repository.text_embedding_input_builder import (
    TextEmbeddingInputBuilder,
)
from src.rag_system.search.repository.elastic.setup.elastic_client import logger
from src.rag_system.search.repository.reranking.reranker_interface import RerankerInterface


class LLMRerankingResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ranked_ids: tuple[str, ...] = Field(
        default_factory=tuple,
        description=(
            "Candidate document IDs ordered from most relevant to least relevant. "
            "Only use IDs present in the candidate list."
        ),
    )


LLM_RERANKER_PROMPT = """You are a reranker for a music sheet retrieval system.

Given a user query and a list of candidate lead sheets, order the candidates from
most relevant to least relevant.

Rules:
- Only return candidate IDs that appear in the provided list.
- Do not invent IDs.
- Prefer candidates that satisfy explicit constraints in the query.
- Consider title, artist, genre, difficulty, key, meter, musical structure,
  lyrics, scene, mood, and analysis when available.
- If the query is in Spanish, interpret it normally; do not penalize English
  metadata if it satisfies the request.
- Return the best candidates first.
"""


class LLMReranker(RerankerInterface):
    def __init__(
        self,
        model_name: str = "gpt-4.1-mini",
        text_mode: str = "compact",
        temperature: float = 0.0,
        request_timeout: int = 60,
    ) -> None:
        self.model_name = model_name
        self._model = self._init_model(model_name, temperature, request_timeout)
        self._structured_llm = self._model.with_structured_output(LLMRerankingResult)
        self._text_input_builder = TextEmbeddingInputBuilder()
        self._text_mode = text_mode
        self._base_chain = self._generate_chain()

    def rerank(
        self,
        query: Query,
        candidates: Sequence[RetrievedSheetMusic],
        top_k: int,
    ) -> list[RetrievedSheetMusic]:
        if not candidates:
            return []

        candidate_map = {candidate.document_id: candidate for candidate in candidates}
        candidates_text = self._build_candidates_text(candidates)

        try:
            result = self._base_chain.invoke(
                {
                    "query": query.value,
                    "candidates": candidates_text,
                    "top_k": top_k,
                }
            )
        except Exception as exc:
            logger.error(f"Error reranking with LLM: {exc}")
            return list(candidates[:top_k])

        ordered: list[RetrievedSheetMusic] = []
        seen: set[str] = set()
        for document_id in result.ranked_ids:
            if document_id in seen:
                continue
            candidate = candidate_map.get(document_id)
            if candidate is None:
                continue
            seen.add(document_id)
            ordered.append(candidate)

        for candidate in candidates:
            if candidate.document_id not in seen:
                ordered.append(candidate)

        rescored = [
            replace(candidate, rerank_score=1.0 / (rank + 1))
            for rank, candidate in enumerate(ordered)
        ]
        return rescored[:top_k]

    def _build_candidates_text(
        self,
        candidates: Sequence[RetrievedSheetMusic],
    ) -> str:
        chunks: list[str] = []
        for index, candidate in enumerate(candidates, start=1):
            reranker_text = self._text_input_builder.build_reranker_text(
                candidate.sheet_music,
                mode=self._text_mode,
            )
            chunks.append(
                f"[{index}] id={candidate.document_id}\n{reranker_text}"
            )
        return "\n\n".join(chunks)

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

    def _generate_chain(self) -> Runnable:
        prompt_template = ChatPromptTemplate.from_messages(
            [
                ("system", LLM_RERANKER_PROMPT),
                (
                    "human",
                    "<QUERY>{query}</QUERY>\n"
                    "<TOP_K>{top_k}</TOP_K>\n"
                    "<CANDIDATES>\n{candidates}\n</CANDIDATES>",
                ),
            ]
        )
        return prompt_template | self._structured_llm
