from __future__ import annotations

from dataclasses import replace
from typing import Sequence

from sentence_transformers import CrossEncoder

from src.rag_system.search.domain.query import Query
from src.rag_system.search.domain.retrieved_sheet_music import RetrievedSheetMusic
from src.rag_system.search.repository.elastic.repository.text_embedding_input_builder import TextEmbeddingInputBuilder
from src.rag_system.search.repository.reranking.reranker_interface import RerankerInterface


class CrossEncoderReranker(RerankerInterface):
    def __init__(
        self,
        model_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2",
        device: str = "cpu",
        text_mode: str = "default",
    ) -> None:
        self._model = CrossEncoder(model_name, device=device)
        self._text_input_builder = TextEmbeddingInputBuilder()
        self._text_mode = text_mode

    def rerank(
        self,
        query: Query,
        candidates: Sequence[RetrievedSheetMusic],
        top_k: int,
    ) -> list[RetrievedSheetMusic]:
        if not candidates:
            return []

        pairs = [
            (
                query.value,
                self._text_input_builder.build_reranker_text(
                    candidate.sheet_music,
                    mode=self._text_mode,
                ),
            )
            for candidate in candidates
        ]
        scores = self._model.predict(pairs)

        rescored = [
            replace(candidate, rerank_score=float(score))
            for candidate, score in zip(candidates, scores)
        ]
        rescored.sort(
            key=lambda candidate: (
                candidate.rerank_score
                if candidate.rerank_score is not None
                else float("-inf")
            ),
            reverse=True,
        )
        return rescored[:top_k]
