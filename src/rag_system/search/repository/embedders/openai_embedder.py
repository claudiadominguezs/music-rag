import numpy as np
from openai import OpenAI

from src.rag_system.search.repository.embedders.embedder_mixto import EmbedderMixto, EmbeddingMode


class OpenAIEmbedder(EmbedderMixto):
    def __init__(
        self,
        model_name: str = "text-embedding-3-small",
    ) -> None:
        self._model_name = model_name
        self._client = OpenAI()

    @property
    def mode(self) -> EmbeddingMode:
        return EmbeddingMode.EXTERNAL

    @property
    def vector_size(self) -> int | None:
        if self._model_name == "text-embedding-3-small":
            return 1536
        if self._model_name == "text-embedding-3-large":
            return 3072
        return None

    @property
    def inference_id(self) -> str | None:
        return None

    def embed_query(self, query: str) -> np.ndarray | None:
        return self._embed(query)

    def embed_text(self, text: str) -> np.ndarray | None:
        return self._embed(text)

    def _embed(self, text: str) -> np.ndarray | None:
        cleaned = text.strip()
        if not cleaned:
            return None

        response = self._client.embeddings.create(
            model=self._model_name,
            input=cleaned,
        )
        vector = response.data[0].embedding
        return np.array(vector, dtype=np.float32)
