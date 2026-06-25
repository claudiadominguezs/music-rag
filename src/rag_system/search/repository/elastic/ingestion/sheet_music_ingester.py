import sys

from tqdm import tqdm

from src.rag_system.search.domain.sheet_music import SheetMusic
from src.rag_system.search.repository.elastic.repository import SheetMusicRepositoryInterface
from src.rag_system.search.repository.embedders.embedder_mixto import EmbedderMixto
from src.rag_system.search.repository.embedders.musical_embedder import MusicalEmbedder
from src.shared.reader.sheet_music_reader_interface import SheetMusicReaderInterface


class SheetMusicIngester:
    def __init__(
        self,
        reader: SheetMusicReaderInterface,
        repository: SheetMusicRepositoryInterface,
    ) -> None:
        self._reader = reader
        self._repository = repository

    def ingest(
        self,
        *,
        text_embedder: EmbedderMixto | None = None,
        music_embedder: MusicalEmbedder | None = None,
    ) -> int:
        documents = list(self._reader.read_all())
        desc = "Indexing sheet music"
        if text_embedder is not None and music_embedder is not None:
            desc = "Indexing and calculating text/music embeddings"
        elif text_embedder is not None:
            desc = "Indexing and calculating text embeddings"
        elif music_embedder is not None:
            desc = "Indexing and calculating music embeddings"

        documents_progress = tqdm(
            documents,
            total=len(documents),
            desc=desc,
            unit="doc",
            file=sys.stdout,
            dynamic_ncols=True,
        )
        result = self._repository.bulk_upsert(
            documents=documents_progress,
            text_embedder=text_embedder,
            music_embedder=music_embedder,
        )
        print("Documentos indexados")
        return result

    def preview_documents(self, limit: int = 3) -> list[dict[str, object]]:
        preview: list[dict[str, object]] = []

        for position, document in enumerate(self._reader.read_all()):
            if position >= limit:
                break
            preview.append(self._to_preview(document))

        return preview

    @staticmethod
    def _to_preview(document: SheetMusic) -> dict[str, object]:
        source = document.to_elastic_document()
        return {
            "document_id": document.youtube_id,
            "title": document.title,
            "source": source,
        }
