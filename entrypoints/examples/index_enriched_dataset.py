"""Create an Elasticsearch index and ingest the selected enriched dataset."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.append(str(PROJECT_ROOT))

from src.rag_system.search.application.search_runtime import (
    DEFAULT_ENRICHED_DATASET_PATH,
    ingest_documents,
    init_repository,
)

# Edit these values for a different local setup.
INDEX_NAME = "music_rag_enriched"
DATASET_PATH = DEFAULT_ENRICHED_DATASET_PATH
RECREATE_INDEX = True
INDEX_TEXT_EMBEDDINGS = True
INDEX_MUSIC_EMBEDDINGS = False


def main() -> None:
    if not DATASET_PATH.exists():
        raise FileNotFoundError(f"Dataset not found: {DATASET_PATH}")

    repository = init_repository(
        index_name=INDEX_NAME,
        recreate_index=RECREATE_INDEX,
    )
    indexed = ingest_documents(
        repository=repository,
        dataset_path=DATASET_PATH,
        index_text_embedding=INDEX_TEXT_EMBEDDINGS,
        index_music_embedding=INDEX_MUSIC_EMBEDDINGS,
    )
    print(f"Indexed {indexed} documents in '{INDEX_NAME}'.")


if __name__ == "__main__":
    main()
