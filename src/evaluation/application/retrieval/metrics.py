import math
from collections.abc import Collection, Sequence

from src.rag_system.search.domain.retrieved_sheet_music import RetrievedSheetMusic


def _top_document_ids(
    results: Sequence[RetrievedSheetMusic], metric_k: int
) -> list[str]:
    return [result.document_id for result in results[: max(metric_k, 0)]]


def hit_rate_at_k(
    results: Sequence[RetrievedSheetMusic],
    relevant_ids: Collection[str],
    metric_k: int,
) -> float:
    if not relevant_ids or metric_k <= 0:
        return 0.0

    top_ids = _top_document_ids(results, metric_k)
    return 1.0 if any(doc_id in relevant_ids for doc_id in top_ids) else 0.0


def precision_at_k(
    results: Sequence[RetrievedSheetMusic],
    relevant_ids: Collection[str],
    metric_k: int,
) -> float:
    if not relevant_ids or metric_k <= 0:
        return 0.0

    top_ids = _top_document_ids(results, metric_k)
    if not top_ids:
        return 0.0

    hits = sum(1 for doc_id in top_ids if doc_id in relevant_ids)
    return hits / len(top_ids)


def recall_at_k(
    results: Sequence[RetrievedSheetMusic],
    relevant_ids: Collection[str],
    metric_k: int,
) -> float:
    if not relevant_ids or metric_k <= 0:
        return 0.0

    top_ids = _top_document_ids(results, metric_k)
    hits = sum(1 for doc_id in top_ids if doc_id in relevant_ids)
    return hits / len(relevant_ids)


def reciprocal_rank_at_k(
    results: Sequence[RetrievedSheetMusic],
    relevant_ids: Collection[str],
) -> float:
    if not relevant_ids:
        return 0.0

    for rank, result in enumerate(results, start=1):
        if result.document_id in relevant_ids:
            return 1.0 / rank
    return 0.0


def ndcg_at_k(
    results: Sequence[RetrievedSheetMusic],
    relevant_ids: Collection[str],
    metric_k: int,
) -> float:
    if not relevant_ids or metric_k <= 0:
        return 0.0

    top_ids = _top_document_ids(results, metric_k)
    if not top_ids:
        return 0.0

    dcg = 0.0
    for rank, doc_id in enumerate(top_ids, start=1):
        relevance = 1.0 if doc_id in relevant_ids else 0.0
        if relevance > 0:
            dcg += relevance / math.log2(rank + 1)

    ideal_hits = min(len(relevant_ids), len(top_ids))
    if ideal_hits == 0:
        return 0.0

    idcg = sum(1.0 / math.log2(rank + 1) for rank in range(1, ideal_hits + 1))
    return dcg / idcg if idcg > 0 else 0.0
