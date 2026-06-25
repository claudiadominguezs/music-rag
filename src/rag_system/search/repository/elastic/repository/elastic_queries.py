from dataclasses import dataclass
from enum import Enum
from typing import Any

from src.rag_system.search.domain.query import Query
from src.rag_system.search.domain.search_filters import SearchFilters
from src.rag_system.search.repository.embedders.embedder_mixto import EmbedderMixto, EmbeddingMode
from src.rag_system.search.repository.embedders.musical_embedder import MusicalEmbedder


class TextSearchMode(str, Enum):
    LEXICAL = "lexical"
    LEXICAL_ENRICHED = "lexical_enriched"
    SEMANTIC = "semantic"


@dataclass(frozen=True)
class DenseConfig:
    name: str
    vector_field: str
    embedder: EmbedderMixto | MusicalEmbedder


class ElasticQueries:
    _SOURCE_EXCLUDES: list[str] = ["embedding_dense", "music_embedding", "combined_text"]

    _LEXICAL_MATCH_FIELDS: tuple[tuple[str, float, bool], ...] = (
        ("title", 8.0, True),
        ("artists", 6.0, True),
        ("description", 1.5, False),
        ("scene", 1.2, False),
        ("analysis", 1.0, False),
        ("difficulty_reasons", 0.8, False),
        ("complexity_signals", 0.8, False),
        ("difficulty", 0.6, False),
        ("tempo_category", 0.5, False),
        ("length_category", 0.5, False),
    )
    _LEXICAL_PHRASE_FIELDS: tuple[tuple[str, float, int | None], ...] = (
        ("title", 12.0, None),
        ("artists", 10.0, None),
    )

    _LEXICAL_ENRICHED_MATCH_FIELDS = (
        ("title", 8.0, True),
        ("artists", 6.0, True),
        ("description", 1.5, False),
        ("scene", 1.2, False),
        ("analysis", 1.0, False),
        ("difficulty_reasons", 0.8, False),
        ("complexity_signals", 0.8, False),
        ("difficulty", 0.6, False),
        ("tempo_category", 0.5, False),
        ("length_category", 0.5, False),
    )




    def __init__(self, semantic_field: str = "semantic_field") -> None:
        self.semantic_field = semantic_field

    def elastic_query(
        self,
        query: Query,
        *,
        size: int = 10,
        modes: tuple[TextSearchMode | str, ...] | TextSearchMode = (
            TextSearchMode.LEXICAL,
            TextSearchMode.SEMANTIC,
        ),
        dense_configs: tuple[DenseConfig, ...] = (),
        filters: SearchFilters | None = None,
        k: int = 10,
        num_candidates: int = 100,
        rank_window_size: int = 50,
    ) -> dict[str, Any]:
        if isinstance(modes, (str, TextSearchMode)):
            modes = (modes,)

        enabled_text_modes = {TextSearchMode(mode) for mode in modes}

        if not enabled_text_modes and not dense_configs:
            raise ValueError("At least one text search mode or dense config is required")

        if not enabled_text_modes and len(dense_configs) == 1:
            return self._dense_query(
                query=query,
                dense_config=dense_configs[0],
                size=size,
                filters=filters,
                k=k,
                num_candidates=num_candidates,
            )

        if len(enabled_text_modes) == 1 and not dense_configs:
            mode = next(iter(enabled_text_modes))
            if mode == TextSearchMode.LEXICAL:
                return self._lexical_query(query=query, size=size, filters=filters)
            if mode == TextSearchMode.LEXICAL_ENRICHED:
                return self._lexical_query(
                    query=query,
                    size=size,
                    filters=filters,
                    enriched=True,
                )
            if mode == TextSearchMode.SEMANTIC:
                return self._semantic_query(query=query, size=size, filters=filters)
            raise ValueError(f"Unsupported text search mode: {mode}")

        retrievers: list[dict[str, Any]] = []
        if TextSearchMode.LEXICAL in enabled_text_modes:
            retrievers.append(
                self._build_standard_retriever(
                    elastic_query=self._build_lexical_query(query),
                    filters=filters,
                )
            )
        if TextSearchMode.LEXICAL_ENRICHED in enabled_text_modes:
            retrievers.append(
                self._build_standard_retriever(
                    elastic_query=self._build_lexical_query(query, enriched=True),
                    filters=filters,
                )
            )
        if TextSearchMode.SEMANTIC in enabled_text_modes:
            retrievers.append(
                self._build_standard_retriever(
                    elastic_query=self._build_semantic_query(query),
                    filters=filters,
                )
            )
        for dense_config in dense_configs:
            retrievers.append(
                self._build_dense_retriever(
                    query=query,
                    dense_config=dense_config,
                    filters=filters,
                    k=k,
                    num_candidates=num_candidates,
                )
            )
        if not retrievers:
            raise ValueError("No retrievers could be built from the provided nodes")

        return self._build_rrf_search_body(
            retrievers=retrievers,
            size=size,
            rank_window_size=rank_window_size,
        )

    def _lexical_query(
        self,
        query: Query,
        filters: SearchFilters | None = None,
        size: int = 10,
        *,
        enriched: bool = False,
    ) -> dict[str, Any]:
        query_clause = self._apply_filters_to_query_clause(
            clause=self._build_lexical_query(query, enriched=enriched),
            filters=filters,
        )
        return self._build_standard_search_body(
            query_clause=query_clause,
            size=size,
        )

    def _semantic_query(
        self, query: Query, filters: SearchFilters | None = None, size: int = 10
    ) -> dict[str, Any]:
        query_clause = self._apply_filters_to_query_clause(
            clause=self._build_semantic_query(query=query),
            filters=filters,
        )
        return self._build_standard_search_body(
            query_clause=query_clause,
            size=size,
        )

    def _dense_query(
        self,
        query: Query,
        dense_config: DenseConfig,
        filters: SearchFilters | None = None,
        size: int = 10,
        k: int = 10,
        num_candidates: int = 100,
    ) -> dict[str, Any]:
        return {
            "knn": self._build_knn_query(
                query=query,
                dense_config=dense_config,
                filters=filters,
                k=k,
                num_candidates=num_candidates,
            ),
            "size": size,
            "_source": self._build_source_configuration(),
        }

    @staticmethod
    def _build_match_clause(
        *, field: str, query_text: str, boost: float, fuzziness: bool = True
    ) -> dict[str, Any]:
        field_query = {
            "query": query_text,
            "boost": boost,
        }
        if fuzziness:
            field_query["fuzziness"] = "AUTO"
            field_query["prefix_length"] = 1

        return {
            "match": {field: field_query},
        }

    @staticmethod
    def _build_match_phrase_clause(
        *, field: str, query_text: str, boost: float, slop: int | None = None
    ) -> dict[str, Any]:
        phrase_query = {
            "query": query_text,
            "boost": boost,
        }
        if slop is not None:
            phrase_query["slop"] = slop
        return {
            "match_phrase": {field: phrase_query},
        }

    def _build_lexical_query(
        self,
        query: Query,
        *,
        enriched: bool = False,
    ) -> dict[str, Any]:
        match_fields = (
            self._LEXICAL_ENRICHED_MATCH_FIELDS
            if enriched
            else self._LEXICAL_MATCH_FIELDS
        )
        clauses: list[dict[str, Any]] = [
            self._build_match_clause(
                field=field,
                query_text=query.value,
                boost=boost,
                fuzziness=fuzziness,
            )
            for field, boost, fuzziness in match_fields
        ]
        clauses.extend(
            self._build_match_phrase_clause(
                field=field,
                query_text=query.value,
                boost=boost,
                slop=slop,
            )
            for field, boost, slop in self._LEXICAL_PHRASE_FIELDS
        )

        return {
            "bool": {
                "should": clauses,
                "minimum_should_match": 1,
            }
        }

    def _build_semantic_query(self, query: Query) -> dict[str, Any]:
        return {"semantic": {"field": self.semantic_field, "query": query.value}}

    def _build_knn_query(
        self,
        *,
        query: Query,
        dense_config: DenseConfig,
        filters: SearchFilters | None = None,
        k: int = 10,
        num_candidates: int = 100,
    ) -> dict[str, Any]:
        knn: dict[str, Any] = {
            "field": dense_config.vector_field,
            "k": k,
            "num_candidates": max(num_candidates, k),
        }
        embedder = dense_config.embedder
        if isinstance(embedder, MusicalEmbedder):
            vector = embedder.embed_query(query.value)
            if vector is None:
                raise ValueError("Music embedder did not return a query vector")

            knn["query_vector"] = vector.tolist()

        elif embedder.mode == EmbeddingMode.EXTERNAL:
            vector = embedder.embed_query(query.value)
            if vector is None:
                raise ValueError("External embedder did not return a query vector")

            knn["query_vector"] = vector.tolist()

        else:
            if not embedder.inference_id:
                raise ValueError("Elastic inference mode requires inference_id")

            knn["query_vector_builder"] = {
                "text_embedding": {
                    "model_id": embedder.inference_id,
                    "model_text": query.value,
                }
            }

        knn_filter = self._build_bool_filter(filters)
        if knn_filter:
            knn["filter"] = knn_filter

        return knn

    def _build_standard_search_body(
        self, query_clause: dict[str, Any], size: int
    ) -> dict[str, Any]:
        return {
            "query": query_clause,
            "size": size,
            "_source": self._build_source_configuration(),
        }

    def _build_source_configuration(self) -> dict[str, Any]:
        return {"excludes": self._SOURCE_EXCLUDES}

    def _build_standard_retriever(
        self,
        *,
        elastic_query: dict[str, Any],
        filters: SearchFilters | None = None,
    ) -> dict[str, Any]:
        return {
            "standard": {
                "query": self._apply_filters_to_query_clause(
                    clause=elastic_query,
                    filters=filters,
                ),
            }
        }

    def _build_dense_retriever(
        self,
        query: Query,
        dense_config: DenseConfig,
        filters: SearchFilters | None = None,
        k: int = 10,
        num_candidates: int = 100,
    ) -> dict[str, Any]:
        return {
            "knn": self._build_knn_query(
                query=query,
                dense_config=dense_config,
                filters=filters,
                k=k,
                num_candidates=num_candidates,
            )
        }

    def _build_rrf_search_body(
        self,
        retrievers: list[dict[str, Any]],
        size: int = 10,
        rank_window_size: int = 50,
    ) -> dict[str, Any]:
        if not retrievers:
            raise ValueError("At least one retriever is required")
        return {
            "retriever": {
                "rrf": {
                    "retrievers": retrievers,
                    "rank_window_size": max(rank_window_size, size),
                }
            },
            "size": size,
            "_source": self._build_source_configuration(),
        }

    def _apply_filters_to_query_clause(
        self,
        *,
        clause: dict[str, Any],
        filters: SearchFilters | None,
    ) -> dict[str, Any]:
        filter_clauses, must_not_clauses = self._build_filter_clauses(filters)
        if not filter_clauses and not must_not_clauses:
            return clause

        bool_query: dict[str, Any] = {"must": [clause]}
        if filter_clauses:
            bool_query["filter"] = filter_clauses
        if must_not_clauses:
            bool_query["must_not"] = must_not_clauses

        return {"bool": bool_query}

    def _build_bool_filter(
        self, filters: SearchFilters | None
    ) -> dict[str, Any] | None:
        filter_clauses, must_not_clauses = self._build_filter_clauses(filters)

        if not filter_clauses and not must_not_clauses:
            return None

        bool_filter: dict[str, Any] = {}

        if filter_clauses:
            bool_filter["filter"] = filter_clauses

        if must_not_clauses:
            bool_filter["must_not"] = must_not_clauses

        return {
            "bool": bool_filter,
        }

    @classmethod
    def _build_filter_clauses(
        cls,
        filters: SearchFilters | None,
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        if filters is None or filters.is_empty():
            return [], []

        filter_clauses: list[dict[str, Any]] = []
        must_not_clauses: list[dict[str, Any]] = []

        # SearchFilters can contain broad intent extracted from the query.
        # Only objective, reliable fields are applied here as hard Elasticsearch filters.
        term_filters = (
            ("meter", "meter"),
            ("key_signature", "key_signature"),
            ("length_category", "length_category"),
            ("has_meter_changes", "has_meter_changes"),
            ("has_key_changes", "has_key_changes"),
        )
        for filter_attr, elastic_field in term_filters:
            cls._append_term_clause(
                filter_clauses,
                field=elastic_field,
                value=getattr(filters, filter_attr),
            )


        repeated_term_filters: tuple[tuple[str, str], ...] = ()
        for filter_attr, elastic_field in repeated_term_filters:
            cls._append_term_clauses(
                filter_clauses,
                field=elastic_field,
                values=getattr(filters, filter_attr),
            )

        excluded_term_filters: tuple[tuple[str, str], ...] = (
            ("exclude_genres", "genre"),
        )
        for filter_attr, elastic_field in excluded_term_filters:
            cls._append_term_clauses(
                must_not_clauses,
                field=elastic_field,
                values=getattr(filters, filter_attr),
            )

        range_filters = (
            ("measure_count", "min_measure_count", "max_measure_count"),
            ("accidental_count", "min_accidental_count", "max_accidental_count"),
            ("repeat_count", "min_repeat_count", "max_repeat_count"),
            ("tuplet_count", "min_tuplet_count", None),
        )
        for elastic_field, min_attr, max_attr in range_filters:
            cls._append_range_clause(
                filter_clauses,
                field=elastic_field,
                minimum=getattr(filters, min_attr) if min_attr else None,
                maximum=getattr(filters, max_attr) if max_attr else None,
            )

        for tuplet_type in filters.tuplet_types:
            cls._append_range_clause(
                filter_clauses,
                field=f"tuplet_type_counts.{tuplet_type}",
                minimum=1,
            )

        return filter_clauses, must_not_clauses

    @staticmethod
    def _has_filter_value(value: Any) -> bool:
        return value is not None and value != ""

    @classmethod
    def _append_term_clause(
        cls,
        clauses: list[dict[str, Any]],
        *,
        field: str,
        value: Any,
    ) -> None:
        if cls._has_filter_value(value):
            clauses.append(cls._term_clause(field, value))

    @classmethod
    def _append_term_clauses(
        cls,
        clauses: list[dict[str, Any]],
        *,
        field: str,
        values: tuple[Any, ...],
    ) -> None:
        clauses.extend(
            cls._term_clause(field, value)
            for value in values
            if cls._has_filter_value(value)
        )

    @classmethod
    def _append_any_term_clause(
        cls,
        clauses: list[dict[str, Any]],
        *,
        field: str,
        values: tuple[Any, ...],
    ) -> None:
        term_clauses = [
            cls._term_clause(field, value)
            for value in values
            if cls._has_filter_value(value)
        ]
        if not term_clauses:
            return
        if len(term_clauses) == 1:
            clauses.append(term_clauses[0])
            return
        clauses.append(
            {
                "bool": {
                    "should": term_clauses,
                    "minimum_should_match": 1,
                }
            }
        )

    @classmethod
    def _append_range_clause(
        cls,
        clauses: list[dict[str, Any]],
        *,
        field: str,
        minimum: int | float | None = None,
        maximum: int | float | None = None,
    ) -> None:
        range_clause = cls._range_clause(
            field,
            minimum=minimum,
            maximum=maximum,
        )
        if range_clause:
            clauses.append(range_clause)

    @staticmethod
    def _term_clause(field: str, value: Any) -> dict[str, Any]:
        if isinstance(value, str):
            return {
                "term": {
                    field: {
                        "value": value,
                        "case_insensitive": True,
                    }
                }
            }
        return {"term": {field: value}}

    @staticmethod
    def _range_clause(
        field: str,
        *,
        minimum: int | float | None,
        maximum: int | float | None,
    ) -> dict[str, Any] | None:
        range_value: dict[str, Any] = {}
        if minimum is not None:
            range_value["gte"] = minimum
        if maximum is not None:
            range_value["lte"] = maximum
        if not range_value:
            return None
        return {"range": {field: range_value}}
