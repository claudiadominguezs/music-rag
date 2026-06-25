import json
from pathlib import Path
from typing import Iterable

from src.rag_system.search.domain.sheet_music import SheetMusic
from src.shared.reader.sheet_music_reader_interface import SheetMusicReaderInterface


class JsonlSheetMusicReader(SheetMusicReaderInterface):
    def __init__(self, file_path: str | Path) -> None:
        self.file_path = Path(file_path)

    def read_all(self) -> Iterable[SheetMusic]:
        try:
            with self.file_path.open("r", encoding="utf-8") as file:
                for line in file:
                    row = line.strip()
                    if not row:
                        continue

                    data = json.loads(row)
                    yield SheetMusic.from_dict(data)
        except FileNotFoundError as exc:
            raise FileNotFoundError(
                f"No se encontró el archivo: {self.file_path}"
            ) from exc
        except json.JSONDecodeError as exc:
            print(f"Se ha saltado una linea corrupta en el JSONL. Error: {exc}")
