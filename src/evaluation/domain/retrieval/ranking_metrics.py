from dataclasses import dataclass


@dataclass(slots=True)
class RankingMetrics:

    hit_rate_at_k: float
    precision_at_k: float
    recall_at_k: float
    reciprocal_rank_at_k: float
    ndcg_at_k: float

    def as_dict(self) -> dict[str, float]:
        return {
            "hit_rate_at_k": self.hit_rate_at_k,
            "precision_at_k": self.precision_at_k,
            "recall_at_k": self.recall_at_k,
            "reciprocal_rank": self.reciprocal_rank_at_k,
            "ndcg_at_k": self.ndcg_at_k,
        }
