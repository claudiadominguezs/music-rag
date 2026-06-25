from abc import abstractmethod, ABC

import numpy as np


class Embedder(ABC):
    vector_size: int

    @abstractmethod
    def embed_query(self, text: str) -> np.ndarray:
        raise NotImplementedError

    @abstractmethod
    def embed_text(self, text: str) -> np.ndarray:
        raise NotImplementedError
