from langchain_core.language_models import BaseChatModel
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import Runnable
from langchain_openai import ChatOpenAI

from src.rag_system.search.domain.query import Query
from src.rag_system.search.domain.search_filters import SearchFilters
from src.rag_system.search.repository.elastic.setup.elastic_client import logger
from src.rag_system.search.repository.query_processing.search_filter_extractor_prompt import (
    SEARCH_FILTER_EXTRACTOR_TEMPLATE,
)
from src.rag_system.search.repository.query_processing.search_filters_extractor_interface import (
    SearchFiltersExtractorInterface,
)


class GPTFilterExtractor(SearchFiltersExtractorInterface):

    def __init__(
        self,
        model_name: str,
        response_schema: type[SearchFilters],
        system_prompt: str = SEARCH_FILTER_EXTRACTOR_TEMPLATE,
        temperature: float = 0,
        request_timeout: int = 30,
    ) -> None:
        self.model_name = model_name
        self.model = self._init_model(model_name, temperature, request_timeout)
        self.structured_llm = self.model.with_structured_output(response_schema)
        self._base_chain = self._generate_chain(system_prompt)

    def extract(self, query: Query) -> SearchFilters:
        try:
            filters = self._base_chain.invoke(
                {
                    "query": query.value,
                }
            )
            return filters
        except Exception as exc:
            logger.error(f"⚠️ Error extrayendo filtros musicales: {exc}")
            return SearchFilters()

    @staticmethod
    def _init_model(
        model_name: str, temperature: float, request_timeout: int
    ) -> BaseChatModel:
        return ChatOpenAI(
            model=model_name,
            temperature=temperature,
            timeout=request_timeout,
        )

    def _generate_chain(self, system_prompt: str) -> Runnable:
        prompt_template = ChatPromptTemplate.from_messages(
            [
                ("system", system_prompt),
                (
                    "human",
                    "Extrae los parámetros de la siguiente consulta: <QUERY>{query}</QUERY>",
                ),
            ]
        )
        return prompt_template | self.structured_llm
