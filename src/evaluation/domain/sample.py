from dataclasses import dataclass
from typing import Any


@dataclass(kw_only=True)
class Sample:
    """ Represents a single example from the golden dataset """
    query: str
    query_type: str
    language: str
    relevant_ids: tuple[str, ...]
    reference_answer: str | None = None

    @staticmethod
    def from_dict(data: dict[str, Any]) -> "Sample":
        raw_answer = data.get("reference_answer")

        return Sample(
            query=str(data["query"]),
            query_type=str(data.get("query_type", "unknown")),
            language=str(data.get("language", "unknown")),
            relevant_ids=tuple(str(item) for item in data.get("relevant_ids", [])),
            reference_answer=(str(raw_answer) if raw_answer is not None else None),
        )

    def supports_retrieval_evaluation(self) -> bool:
        return len(self.relevant_ids) > 0

    def supports_generation_evaluation(self) -> bool:
        return self.reference_answer is not None

    def as_dict(self) -> dict[str, Any]:
        return {
            "query": self.query,
            "query_type": self.query_type,
            "language": self.language,
            "relevant_ids": list(self.relevant_ids),
            "reference_answer": self.reference_answer,
        }
