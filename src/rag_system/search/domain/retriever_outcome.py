from dataclasses import dataclass

from src.rag_system.search.domain.retrieved_sheet_music import RetrievedSheetMusic


@dataclass(slots=True)
class RetrieverOutcome:
    retrieved: list[RetrievedSheetMusic]
    reranked: list[RetrievedSheetMusic]
