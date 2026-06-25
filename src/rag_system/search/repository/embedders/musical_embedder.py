from abc import ABC, abstractmethod

import numpy as np

from src.rag_system.search.domain.sheet_music import SheetMusic


class MusicalEmbedder(ABC):

    @property
    @abstractmethod
    def vector_size(self) -> int:
        raise NotImplementedError

    @property
    @abstractmethod
    def model_name(self) -> str:
        raise NotImplementedError

    @abstractmethod
    def embed_query(self, query: str) -> np.ndarray | None:
        """Embed a natural-language music query."""
        raise NotImplementedError

    @abstractmethod
    def embed_score(self, sheet_music: SheetMusic) -> np.ndarray | None:
        """Embed a sheet-music document."""
        raise NotImplementedError

