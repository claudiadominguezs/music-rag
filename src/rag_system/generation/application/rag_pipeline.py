from src.rag_system.search.application.retriever import Retriever
from src.rag_system.generation.domain.answer import Answer
from src.rag_system.generation.domain.context import Context
from src.rag_system.search.domain.query import Query
from src.rag_system.search.domain.search_filters import SearchFilters
from src.rag_system.search.repository.elastic.repository.elastic_queries import DenseConfig, TextSearchMode
from src.rag_system.generation.repository.response_generator_interface import ResponseGenerator
from src.rag_system.search.repository.query_processing.query_rewriter_interface import QueryRewriterInterface


class SheetMusicRAGPipeline:
    def __init__(
        self,
        retriever: Retriever,
        response_generator: ResponseGenerator,
        query_rewriter: QueryRewriterInterface | None = None,
    ) -> None:
        self._retriever = retriever
        self._response_generator = response_generator
        self._query_rewriter = query_rewriter

    def prepare_context(
        self,
        query: Query,
        retrieval_size: int,
        rerank_top_k: int,
        modes: tuple[TextSearchMode | str, ...] = (
            TextSearchMode.LEXICAL,
            TextSearchMode.SEMANTIC,
        ),
        dense_configs: tuple[DenseConfig, ...] = (),
        filters: SearchFilters | None = None,
        k: int = 10,
        num_candidates: int = 100,
        rank_window_size: int = 50,
    ) -> Context:
        retrieval_query = self._rewrite_query_for_retrieval(query)
        outcome = self._retriever.run(
            query=retrieval_query,
            retrieval_size=retrieval_size,
            rerank_top_k=rerank_top_k,
            modes=modes,
            dense_configs=dense_configs,
            filters=filters,
            k=k,
            num_candidates=num_candidates,
            rank_window_size=rank_window_size,
        )

        return Context(documents=outcome.reranked)

    def generate_answer(self, query: Query, context: Context) -> Answer:
        return self._response_generator.generate(query=query, context=context)

    def run_all(
        self,
        query: Query,
        retrieval_size: int,
        rerank_top_k: int,
        modes: tuple[TextSearchMode | str, ...] = (
            TextSearchMode.LEXICAL,
            TextSearchMode.SEMANTIC,
        ),
        filters: SearchFilters | None = None,
        dense_configs: tuple[DenseConfig, ...] = (),
        k: int = 10,
        num_candidates: int = 100,
        rank_window_size: int = 50,
    ) -> Answer:
        context = self.prepare_context(
            query=query,
            retrieval_size=retrieval_size,
            rerank_top_k=rerank_top_k,
            modes=modes,
            filters=filters,
            dense_configs=dense_configs,
            k=k,
            num_candidates=num_candidates,
            rank_window_size=rank_window_size,
        )
        return self.generate_answer(query=query, context=context)

    def _rewrite_query_for_retrieval(self, query: Query) -> Query:
        if self._query_rewriter is None:
            return query
        return self._query_rewriter.rewrite(query)
