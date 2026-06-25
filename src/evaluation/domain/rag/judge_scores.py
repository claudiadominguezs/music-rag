from dataclasses import dataclass, field
from typing import Optional


@dataclass(frozen=True)
class JudgeScores:
    faithfulness: Optional[float] = None  # Is the answer grounded in the context? 1–5
    answer_relevance: Optional[float] = None  # Does the answer address the query well? 1–5
    completeness: Optional[float] = None
    fluency: Optional[float] = None  # 	Is the answer well-written? 1–5
    justification: dict[str, str] = field(default_factory=dict)  # Optional free-text
