from abc import abstractmethod, ABC
from typing import Iterable

from src.rag_system.search.domain.sheet_music import SheetMusic


class SheetMusicReaderInterface(ABC):
    """Input for reading sheet-music records from any source."""

    @abstractmethod
    def read_all(self) -> Iterable[SheetMusic]:
        raise NotImplementedError
