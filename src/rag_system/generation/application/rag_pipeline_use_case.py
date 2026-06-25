from src.rag_system.generation.application.rag_pipeline import SheetMusicRAGPipeline
from src.rag_system.generation.repository.gpt_response_generator import (
    GPTResponseGenerator,
)
from src.rag_system.search.application.retriever import Retriever
from src.rag_system.search.repository.elastic.repository import (
    ElasticsearchSheetMusicRepository,
)
from src.rag_system.search.repository.query_processing.gpt_query_rewriter import (
    GPTQueryRewriter,
)
from src.rag_system.search.repository.reranking.cross_encoder_reranker import (
    CrossEncoderReranker,
)


def rag_pipeline_use_case(
    repository: ElasticsearchSheetMusicRepository,
    *,
    rewrite_queries: bool = False,
) -> SheetMusicRAGPipeline:
    reranker = CrossEncoderReranker()
    retriever = Retriever(
        repository=repository,
        reranker=reranker,
    )
    response_generator = GPTResponseGenerator(
        model_name="gpt-4.1-mini",
    )
    query_rewriter = (
        GPTQueryRewriter(
            model_name="gpt-4.1-mini",
            temperature=0.0,
            request_timeout=30,
        )
        if rewrite_queries
        else None
    )
    return SheetMusicRAGPipeline(
        retriever=retriever,
        response_generator=response_generator,
        query_rewriter=query_rewriter,
    )


