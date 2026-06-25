from typing import Any


PARENT_METADATA_FIELDS: tuple[str, ...] = (
    "genre",
    "description",
    "scene",
    "analysis",
    "difficulty",
    "difficulty_score",
    "meter",
    "key_signature",
    "tempo_category",
    "length_category",
    "has_lyrics",
    "score_pdf_path",
    "score_page_image_paths",
)


def build_parent_metadata(row: dict[str, Any]) -> dict[str, Any]:
    return {field: row.get(field) for field in PARENT_METADATA_FIELDS if field in row}
