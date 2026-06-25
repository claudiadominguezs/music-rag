import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.append(str(PROJECT_ROOT))

from rich import print

from src.rag_system.search.repository.elastic.repository import DenseConfig
from src.rag_system.generation.application.rag_pipeline import SheetMusicRAGPipeline
from src.rag_system.generation.application.rag_pipeline_use_case import rag_pipeline_use_case
from src.rag_system.search.application.search_runtime import (
    DEFAULT_ENRICHED_DATASET_PATH,
    init_repository,
)
from src.rag_system.search.domain.query import Query
from src.rag_system.search.domain.search_filters import SearchFilters
from src.rag_system.search.repository.elastic.repository.elastic_queries import (
    TextSearchMode,
)
from src.rag_system.search.repository.query_processing.gpt_filter_extractor import (
    GPTFilterExtractor,
)
from src.rag_system.search.repository.embedders.openai_embedder import OpenAIEmbedder

def run_example_rag(rag_pipeline: SheetMusicRAGPipeline) -> None:
    query_text = "Dame una partitura melancólica"
    query = Query(value=query_text)

    filter_extractor = GPTFilterExtractor(
        model_name="gpt-4.1-mini",
        response_schema=SearchFilters,
        temperature=0.0,
        request_timeout=30,
    )

    filters = filter_extractor.extract(query)
    print(f"[bold cyan]Filters:[/bold cyan]\n{filters.model_dump(exclude_none=True)}")

    text_embedder = OpenAIEmbedder(model_name="text-embedding-3-small")
    text_dense = DenseConfig(
        name="text_dense",
        vector_field="embedding_dense",
        embedder=text_embedder,
    )

    context = rag_pipeline.prepare_context(
        query=query,
        retrieval_size=10,
        rerank_top_k=10,
        modes=TextSearchMode.SEMANTIC,
        dense_configs=(text_dense,),
        filters=filters,
    )
    answer = rag_pipeline.generate_answer(query=query, context=context)

    print(
        f"[bold yellow]Question:[/bold yellow]\n{query_text}\n"
        f"[bold yellow]Answer:[/bold yellow]\n{answer.text}"
    )


def main() -> None:
    repository = init_repository(
        index_name="music_rag_enriched",
        recreate_index=False,
    )
    rag_pipeline = rag_pipeline_use_case(repository, rewrite_queries=True)

    print(f"Dataset path: {DEFAULT_ENRICHED_DATASET_PATH}")
    run_example_rag(rag_pipeline)
