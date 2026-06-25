from abc import abstractmethod, ABC

from src.rag_system.search.domain.query import Query
from src.rag_system.search.domain.search_filters import SearchFilters


class SearchFiltersExtractorInterface(ABC):
    @abstractmethod
    def extract(self, query: Query) -> SearchFilters:
        raise NotImplementedError
