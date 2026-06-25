from typing import Any

from elasticsearch import Elasticsearch


def build_settings(language: str = "english") -> dict[str, Any]:
    lang = language.strip().lower()

    if lang == "english":
        return {
            "analysis": {
                "filter": {
                    "en_stop": {"type": "stop", "stopwords": "_english_"},
                    "en_light_stem": {
                        "type": "stemmer",
                        "language": "light_english",
                    },
                },
                "analyzer": {
                    "en_text": {
                        "tokenizer": "standard",
                        "filter": [
                            "lowercase",
                            "asciifolding",
                            "en_stop",
                            "en_light_stem",
                        ],
                    }
                },
            }
        }

    if lang == "spanish":
        return {
            "analysis": {
                "filter": {
                    "es_stop": {"type": "stop", "stopwords": "_spanish_"},
                    "es_light_stem": {
                        "type": "stemmer",
                        "language": "light_spanish",
                    },
                },
                "analyzer": {
                    "es_text": {
                        "tokenizer": "standard",
                        "filter": [
                            "lowercase",
                            "asciifolding",
                            "es_stop",
                            "es_light_stem",
                        ],
                    }
                },
            }
        }

    raise ValueError("language must be 'english' or 'spanish'")


def build_mappings(
    *,
    language: str = "english",
    dense_vector_dims: int | None = None,
    music_vector_dims: int | None = None,
    semantic_inference_id: str | None = None,
) -> dict[str, Any]:

    analyzer_name = "en_text" if language.strip().lower() == "english" else "es_text"

    properties: dict[str, Any] = {
        "score_id": {"type": "keyword"},
        "youtube_id": {"type": "keyword"},
        "title": {"type": "text", "analyzer": analyzer_name},
        "artists": {"type": "text", "analyzer": analyzer_name},
        "genre": {"type": "keyword"},
        "background": {"type": "text", "index": False},
        "description": {"type": "text", "analyzer": analyzer_name},
        "scene": {"type": "text", "analyzer": analyzer_name},
        "analysis": {"type": "text", "analyzer": analyzer_name},
        "leadsheet": {"type": "text", "index": False},
        "combined_text": {"type": "text", "index": False},
        "difficulty": {"type": "keyword"},
        "difficulty_score": {"type": "integer"},
        "difficulty_explanation": {"type": "text", "index": False},
        "difficulty_reasons": {"type": "text", "analyzer": analyzer_name},
        "difficulty_metadata_signals": {"type": "text", "index": False},
        "meter": {"type": "keyword"},
        "meter_changes": {"type": "keyword"},
        "has_meter_changes": {"type": "boolean"},
        "meter_change_count": {"type": "integer"},
        "key_signature": {"type": "keyword"},
        "key_changes": {"type": "keyword"},
        "has_key_changes": {"type": "boolean"},
        "key_change_count": {"type": "integer"},
        "tempo_bpm": {"type": "integer"},
        "tempo_text": {"type": "keyword"},
        "tempo_category": {"type": "keyword"},
        "length_category": {"type": "keyword"},
        "duration_seconds": {"type": "float"},
        "duration_quarter_length": {"type": "float"},
        "measure_count": {"type": "integer"},
        "unique_chord_count": {"type": "integer"},
        "chord_density": {"type": "float"},
        "accidental_count": {"type": "integer"},
        "repeat_count": {"type": "integer"},
        "complexity_signals": {"type": "keyword"},
        "has_lyrics": {"type": "boolean"},
        "tuplet_count": {"type": "integer"},
        "tuplet_type_counts": {"type": "object", "dynamic": True},
        "score_pdf_path": {"type": "keyword", "index": False},
        "score_page_image_paths": {"type": "keyword", "index": False},
        "instruments": {"type": "keyword"},
        "style_tags": {"type": "keyword"},
    }

    if dense_vector_dims is not None:
        properties["embedding_dense"] = {
            "type": "dense_vector",
            "dims": dense_vector_dims,
            "index": True,
            "similarity": "cosine",
        }

    if music_vector_dims is not None:
        properties["music_embedding"] = {
            "type": "dense_vector",
            "dims": music_vector_dims,
            "index": True,
            "similarity": "cosine",
        }

    if semantic_inference_id is not None:
        properties["semantic_field"] = {
            "type": "semantic_text",
            "inference_id": semantic_inference_id,
        }

    return {"properties": properties}


def create_index(
    client: Elasticsearch,
    *,
    index_name: str,
    settings: dict[str, Any],
    mappings: dict[str, Any],
    recreate: bool = False,
) -> bool:

    if client.indices.exists(index=index_name):
        if not recreate:
            return False
        client.indices.delete(index=index_name)

    client.indices.create(
        index=index_name,
        settings=settings,
        mappings=mappings,
    )
    return True
