from abc import ABC, abstractmethod

from src.rag_system.generation.domain.answer import Answer
from src.rag_system.generation.domain.context import Context
from src.rag_system.search.domain.query import Query


class ResponseGenerator(ABC):
    @abstractmethod
    def generate(self, query: Query, context: Context) -> Answer:
        raise NotImplementedError
