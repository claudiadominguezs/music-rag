from langchain_core.language_models import BaseChatModel
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import Runnable
from langchain_openai import ChatOpenAI

from src.rag_system.search.domain.query import Query
from src.rag_system.search.repository.elastic.setup.elastic_client import logger
from src.rag_system.search.repository.query_processing.query_rewriter_interface import QueryRewriterInterface
from src.rag_system.search.repository.query_processing.query_rewriter_prompt import QUERY_REWRITER_TEMPLATE


class GPTQueryRewriter(QueryRewriterInterface):
    def __init__(
        self,
        model_name: str,
        system_prompt: str = QUERY_REWRITER_TEMPLATE,
        temperature: float = 0.0,
        request_timeout: int = 30,
    ) -> None:
        self.model_name = model_name
        self._model = self._init_model(model_name, temperature, request_timeout)
        self._base_chain = self._generate_chain(system_prompt)

    def rewrite(self, query: Query) -> Query:
        try:
            rewritten = self._base_chain.invoke({"query": query.value}).strip()
        except Exception as exc:
            logger.error(f"Error rewriting query for retrieval: {exc}")
            return query

        if not rewritten:
            return query

        return Query(value=rewritten)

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

    def _generate_chain(self, system_prompt: str) -> Runnable:
        prompt_template = ChatPromptTemplate.from_messages(
            [
                ("system", system_prompt),
                ("human", "<QUERY>{query}</QUERY>"),
            ]
        )
        return prompt_template | self._model | StrOutputParser()
