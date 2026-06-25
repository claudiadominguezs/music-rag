from abc import ABC, abstractmethod
from enum import Enum

import numpy as np


class EmbeddingMode(str, Enum):
    """How embeddings are produced"""

    EXTERNAL = "external"
    ELASTIC_INFERENCE = "elastic_inference"


class EmbedderMixto(ABC):
    """Supports external vectors or Elastic inference mode."""

    @property
    @abstractmethod
    def mode(self) -> EmbeddingMode:
        raise NotImplementedError

    @property
    @abstractmethod
    def vector_size(self) -> int | None:
        raise NotImplementedError

    @property
    @abstractmethod
    def inference_id(self) -> str | None:
        raise NotImplementedError

    @abstractmethod
    def embed_query(self, query: str) -> np.ndarray | None:
        """Return query vector only for EXTERNAL mode."""
        raise NotImplementedError

    @abstractmethod
    def embed_text(self, text: str) -> np.ndarray | None:
        """Return document vector only for EXTERNAL mode."""
        raise NotImplementedError
