import os
import sys
from pathlib import Path

from dotenv import load_dotenv

from src.rag_system.search.repository.elastic.create_index.create_index import (
    build_mappings,
    build_settings,
    create_index,
)
from src.rag_system.search.repository.elastic.ingestion.sheet_music_ingester import (
    SheetMusicIngester,
)
from src.rag_system.search.repository.elastic.repository import (
    ElasticsearchSheetMusicRepository,
)
from src.rag_system.search.repository.elastic.setup.elastic_client import (
    create_elasticsearch_client,
    load_config,
)
from src.rag_system.search.repository.embedders.clamp3_music_embedder import (
    Clamp3MusicEmbedder,
    is_clamp3_available,
)
from src.rag_system.search.repository.embedders.openai_embedder import OpenAIEmbedder
from src.shared.reader.jsonl_sheet_music_reader import JsonlSheetMusicReader


PROJECT_ROOT = Path(__file__).resolve().parents[4]
ENV_ROOT = PROJECT_ROOT / "elastic-start-local" / ".env"
DEFAULT_ENRICHED_DATASET_PATH = (
    PROJECT_ROOT
    / "data"
    / "output"
    / "enriched"
    / "all_wikimt-x-difficulty-enriched.jsonl"
)

load_dotenv(ENV_ROOT)
load_dotenv()


def default_dataset_path() -> Path:
    candidates = [
        DEFAULT_ENRICHED_DATASET_PATH,
        PROJECT_ROOT
        / "data"
        / "output"
        / "enriched"
        / "wikimt-x-difficulty-enriched.jsonl",
        PROJECT_ROOT
        / "data"
        / "output"
        / "enriched"
        / "wikimt-x-structural-enriched.jsonl",
        PROJECT_ROOT / "data" / "input" / "reduced" / "dataset_reduced_50_items.jsonl",
        PROJECT_ROOT / "data" / "input" / "wikimt-x-public.jsonl",
    ]
    return next(path for path in candidates if path.exists())


def init_text_embedder() -> OpenAIEmbedder:
    return OpenAIEmbedder(
        model_name=os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")
    )


def get_index_settings(text_embedder: OpenAIEmbedder | None = None) -> tuple[dict, dict]:
    embedder = text_embedder or init_text_embedder()
    settings = build_settings(language="english")
    mappings = build_mappings(
        language="english",
        dense_vector_dims=embedder.vector_size,
        music_vector_dims=768,
        semantic_inference_id=os.getenv(
            "ELASTIC_SEMANTIC_INFERENCE_ID", ".elser-2-elasticsearch"
        ),
    )
    return settings, mappings


def init_repository(
    index_name: str,
    recreate_index: bool = False,
) -> ElasticsearchSheetMusicRepository:
    elastic_config = load_config(ENV_ROOT)
    client = create_elasticsearch_client(elastic_config)

    settings, mappings = get_index_settings()
    create_index(
        client=client,
        index_name=index_name,
        settings=settings,
        mappings=mappings,
        recreate=recreate_index,
    )

    return ElasticsearchSheetMusicRepository(
        client=client,
        index_name=index_name,
        semantic_field="semantic_field",
        vector_field="embedding_dense",
        music_vector_field="music_embedding",
    )


def init_music_embedder() -> Clamp3MusicEmbedder:
    clamp3_root = os.getenv("CLAMP3_ROOT")
    if not is_clamp3_available(clamp3_root):
        raise RuntimeError(
            "CLaMP3 is not configured. Set CLAMP3_ROOT to a valid CLaMP3 installation."
        )

    return Clamp3MusicEmbedder(
        clamp3_root=clamp3_root,
        python_executable=os.getenv("CLAMP3_PYTHON", sys.executable),
        model_name=os.getenv("CLAMP3_MODEL_NAME", "clamp3"),
    )


def ingest_documents(
    repository: ElasticsearchSheetMusicRepository,
    dataset_path: Path,
    index_text_embedding: bool = True,
    index_music_embedding: bool = True,
) -> int:
    reader = JsonlSheetMusicReader(dataset_path)
    ingester = SheetMusicIngester(reader=reader, repository=repository)

    text_embedder = init_text_embedder() if index_text_embedding else None
    music_embedder = init_music_embedder() if index_music_embedding else None

    return ingester.ingest(
        text_embedder=text_embedder,
        music_embedder=music_embedder,
    )
