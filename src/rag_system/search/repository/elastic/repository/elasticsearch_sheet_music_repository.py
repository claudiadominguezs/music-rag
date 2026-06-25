from typing import Any, Iterable

from elasticsearch import Elasticsearch, NotFoundError, helpers

from src.rag_system.search.domain.query import Query
from src.rag_system.search.domain.retrieved_sheet_music import RetrievedSheetMusic
from src.rag_system.search.domain.search_filters import SearchFilters
from src.rag_system.search.domain.sheet_music import SheetMusic
from src.rag_system.search.repository.elastic.repository.elastic_queries import (
    DenseConfig,
    ElasticQueries,
    TextSearchMode,
)
from src.rag_system.search.repository.elastic.repository.sheet_music_repository_interface import (
    SheetMusicRepositoryInterface,
)
from src.rag_system.search.repository.embedders.embedder_mixto import EmbedderMixto, EmbeddingMode
from src.rag_system.search.repository.embedders.musical_embedder import MusicalEmbedder
from src.rag_system.search.repository.elastic.repository.text_embedding_input_builder import TextEmbeddingInputBuilder


class ElasticsearchSheetMusicRepository(SheetMusicRepositoryInterface):
    def __init__(
        self,
        client: Elasticsearch,
        index_name: str,
        semantic_field: str = "semantic_field",
        vector_field: str = "embedding_dense",
        music_vector_field: str = "music_embedding",
    ) -> None:
        self._client = client
        self._index_name = index_name
        self._semantic_field = semantic_field
        self._vector_field = vector_field
        self._music_vector_field = music_vector_field

    def bulk_upsert(
        self,
        *,
        documents: Iterable[SheetMusic],
        text_embedder: EmbedderMixto | None = None,
        music_embedder: MusicalEmbedder | None = None,
        include_semantic_field: bool = True,
    ) -> int:
        text_input_builder = TextEmbeddingInputBuilder()
        actions = [
            self._build_index_action(
                document=document,
                text_embedder=text_embedder,
                music_embedder=music_embedder,
                text_input_builder=text_input_builder,
                semantic_field=self._semantic_field if include_semantic_field else None,
            )
            for document in documents
        ]
        actions = [action for action in actions if action is not None]
        if not actions:
            return 0

        helpers.bulk(self._client, actions)
        self._client.indices.refresh(index=self._index_name)
        return len(actions)

    def search(
        self,
        query: Query,
        *,
        size: int = 10,
        modes: tuple[TextSearchMode | str, ...] = (
            TextSearchMode.LEXICAL,
            TextSearchMode.SEMANTIC,
        ),
        dense_configs: tuple[DenseConfig, ...] = (),
        filters: SearchFilters | None = None,
        k: int = 10,
        num_candidates: int = 100,
        rank_window_size: int = 50,
    ) -> list[RetrievedSheetMusic]:
        queries = self._build_elastic_queries()
        body = queries.elastic_query(
            query=query,
            size=size,
            modes=modes,
            dense_configs=dense_configs,
            filters=filters,
            k=k,
            num_candidates=num_candidates,
            rank_window_size=rank_window_size,
        )
        response = self._client.search(index=self._index_name, body=body)
        return self._to_retrieved_documents(response)

    def get_by_id(self, document_id: str) -> RetrievedSheetMusic | None:
        try:
            response = self._client.get(index=self._index_name, id=document_id)
        except NotFoundError:
            return None

        source = response.get("_source", {})
        return RetrievedSheetMusic(
            document_id=str(response.get("_id", document_id)),
            sheet_music=SheetMusic.from_dict(source),
            retrieval_score=None,
        )

    def delete(self, document_id: str) -> None:
        try:
            self._client.delete(index=self._index_name, id=document_id)
        except NotFoundError:
            return

    def _build_index_action(
        self,
        *,
        document: SheetMusic,
        text_embedder: EmbedderMixto | None,
        music_embedder: MusicalEmbedder | None,
        text_input_builder: TextEmbeddingInputBuilder,
        semantic_field: str | None,
    ) -> dict[str, Any] | None:
        source = document.to_elastic_document()
        embedding_text = text_input_builder.build_embedding_text(document)
        source["combined_text"] = embedding_text

        if semantic_field:
            source[semantic_field] = embedding_text

        if text_embedder is not None:
            if not self._attach_text_embedding(
                source=source,
                text=embedding_text,
                text_embedder=text_embedder,
            ):
                return None

        if music_embedder is not None:
            if not self._attach_music_embedding(
                source=source,
                document=document,
                music_embedder=music_embedder,
            ):
                return None

        return {
            "_index": self._index_name,
            "_id": document.youtube_id,
            "_source": source,
        }

    def _attach_text_embedding(
        self,
        *,
        source: dict[str, Any],
        text: str,
        text_embedder: EmbedderMixto,
    ) -> bool:
        if text_embedder.mode != EmbeddingMode.EXTERNAL:
            return True

        vector = text_embedder.embed_text(text)
        if vector is None:
            return False

        source[self._vector_field] = vector.tolist()
        return True

    def _attach_music_embedding(
        self,
        *,
        source: dict[str, Any],
        document: SheetMusic,
        music_embedder: MusicalEmbedder,
    ) -> bool:
        vector = music_embedder.embed_score(document)
        if vector is None:
            return False

        source[self._music_vector_field] = vector.tolist()
        return True

    def _build_elastic_queries(self) -> ElasticQueries:
        return ElasticQueries(
            semantic_field=self._semantic_field,
        )

    @staticmethod
    def _to_retrieved_documents(response: Any) -> list[RetrievedSheetMusic]:
        hits = response.get("hits", {}).get("hits", [])
        results: list[RetrievedSheetMusic] = []

        for hit in hits:
            source = hit.get("_source", {})
            score = hit.get("_score")
            results.append(
                RetrievedSheetMusic(
                    document_id=str(hit.get("_id", source.get("youtube_id", ""))),
                    sheet_music=SheetMusic.from_dict(source),
                    retrieval_score=(
                        float(score) if isinstance(score, (int, float)) else None
                    ),
                )
            )
        return results
