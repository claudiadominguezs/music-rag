from typing import Any


def compute_structural_complexity_score(metadata: dict[str, Any]) -> float:
    note_density = _to_float(metadata.get("note_density"))
    chord_density = _to_float(metadata.get("chord_density"))

    tuplet_count = _to_float(metadata.get("tuplet_count"))
    accidental_count = _to_float(metadata.get("accidental_count"))
    grace_note_count = _to_float(metadata.get("grace_note_count"))

    meter_change_count = _to_float(metadata.get("meter_change_count"))
    key_change_count = _to_float(metadata.get("key_change_count"))

    score = (
        note_density * 1.0
        + chord_density * 2.0
        + tuplet_count * 2.5
        + accidental_count * 0.15
        + grace_note_count * 0.5
        + meter_change_count * 4.0
        + key_change_count * 3.0
    )

    return round(score, 3)


def _to_float(value: object) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0
