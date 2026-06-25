from abc import ABC, abstractmethod

from src.rag_system.splitter.domain.sheet_music_chunk import SheetMusicChunk
from src.rag_system.splitter.domain.sheet_music_splitter_input import SheetMusicSplitterInput


class SheetMusicSplitterInterface(ABC):
    @abstractmethod
    def split(self, score_input: SheetMusicSplitterInput) -> list[SheetMusicChunk]:
        raise NotImplementedError
