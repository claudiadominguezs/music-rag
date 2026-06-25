from abc import ABC, abstractmethod

from src.rag_system.search.domain.query import Query


class QueryRewriterInterface(ABC):
    @abstractmethod
    def rewrite(self, query: Query) -> Query:
        pass
