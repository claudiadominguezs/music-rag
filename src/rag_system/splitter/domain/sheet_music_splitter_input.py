from dataclasses import dataclass
from enum import Enum


class SheetMusicSourceFormat(str, Enum):
    ABC = "abc"
    PDF = "pdf"
    PNG_PAGES = "png_pages"
    MUSICXML = "musicxml"
    MIDI = "midi"


@dataclass(kw_only=True)
class SheetMusicSplitterInput:
    score_id: str
    title: str
    artists: tuple[str, ...] = ()

    input_format: SheetMusicSourceFormat
    content: str | list[str]
