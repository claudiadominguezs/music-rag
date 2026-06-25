from dataclasses import dataclass, field
from typing import Any

from src.rag_system.splitter.domain.sheet_music_splitter_input import SheetMusicSourceFormat


@dataclass(kw_only=True)
class SheetMusicChunk:
    """Local chunk from a complete sheet music file"""

    chunk_id: str
    parent_id: str

    title: str
    artists: tuple[str, ...]

    chunk_index: int

    input_format: SheetMusicSourceFormat
    content: str | list[str]

    text_for_search: str

    start_measure: int | None = None   # first measure of the chunk
    end_measure: int | None = None     # last measure of the chunk

    page_numbers: tuple[int, ...] = ()  # rendered pages where the chunk appears

    structural_metadata: dict[str, Any] = field(default_factory=dict)

    def as_json(self) -> dict[str, Any]:
        return {
            "chunk_id": self.chunk_id,
            "parent_id": self.parent_id,
            "parent_score_id": self.parent_id,
            "title": self.title,
            "artists": list(self.artists),
            "chunk_index": self.chunk_index,
            "input_format": self.input_format.value,
            "content": self.content,
            "text_for_search": self.text_for_search,
            "start_measure": self.start_measure,
            "end_measure": self.end_measure,
            "page_numbers": list(self.page_numbers),
            "structural_metadata": self.structural_metadata,
        }
