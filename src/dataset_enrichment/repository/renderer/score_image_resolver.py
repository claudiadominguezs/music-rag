import re
from pathlib import Path
from typing import Any


def resolve_score_image_paths(
    row: dict[str, Any],
    *,
    score_pages_dir: Path,
) -> list[Path]:
    existing_paths = row.get("difficulty_score_image_paths") or row.get("score_image_paths")
    if isinstance(existing_paths, list):
        paths = [Path(str(path)) for path in existing_paths if str(path).strip()]
        if paths and all(path.exists() for path in paths):
            return paths

    title = str(row.get("title", "") or "").strip()
    if not title:
        raise ValueError("Cannot resolve score image paths without a title")

    expected_dir = score_pages_dir / _title_to_png_stem(title)
    if expected_dir.exists():
        paths = sorted(expected_dir.glob("page_*.png"))
        if paths:
            return paths

    normalized_expected = expected_dir.name.casefold()
    for candidate_dir in score_pages_dir.iterdir():
        if candidate_dir.is_dir() and candidate_dir.name.casefold() == normalized_expected:
            paths = sorted(candidate_dir.glob("page_*.png"))
            if paths:
                return paths

    raise FileNotFoundError(f"Score PNG pages not found for title: {title}")


def resolve_score_image_path(
    row: dict[str, Any],
    *,
    score_png_dir: Path,
) -> Path:
    """Backward-compatible resolver for older single-PNG workflows."""
    title = str(row.get("title", "") or "").strip()
    if not title:
        raise ValueError("Cannot resolve score image path without a title")

    expected = score_png_dir / f"{_title_to_png_stem(title)}.png"
    if expected.exists():
        return expected

    normalized_expected = expected.stem.casefold()
    for candidate in score_png_dir.glob("*.png"):
        if candidate.stem.casefold() == normalized_expected:
            return candidate

    raise FileNotFoundError(f"Score PNG not found for title: {title}")


def _title_to_png_stem(title: str) -> str:
    cleaned = re.sub(r"\s+", "_", title.strip())
    cleaned = re.sub(r"[^A-Za-z0-9._()!,-]+", "_", cleaned)
    return cleaned.strip("_.-") or "score"
