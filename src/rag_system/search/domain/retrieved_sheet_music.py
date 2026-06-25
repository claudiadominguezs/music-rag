from dataclasses import dataclass

from src.rag_system.search.domain.sheet_music import SheetMusic


@dataclass
class RetrievedSheetMusic:
    document_id: str
    sheet_music: SheetMusic
    retrieval_score: float | None = None
    rerank_score: float | None = None
