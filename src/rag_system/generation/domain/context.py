from dataclasses import dataclass, field

from src.rag_system.search.domain.retrieved_sheet_music import RetrievedSheetMusic


@dataclass(kw_only=True)
class Context:
    documents: list[RetrievedSheetMusic] = field(default_factory=list)

    def is_empty(self) -> bool:
        return not self.documents
