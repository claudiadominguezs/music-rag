from typing import Any


def build_chunk_combined_text(chunk: dict[str, Any]) -> str:
    structural = chunk.get("structural_metadata") or {}
    parts = [
        str(chunk.get("title") or ""),
        ", ".join(str(artist) for artist in chunk.get("artists") or []),
        str(chunk.get("genre") or ""),
        str(chunk.get("difficulty") or ""),
        str(chunk.get("description") or ""),
        str(chunk.get("scene") or ""),
        str(chunk.get("text_for_search") or ""),
        " ".join(str(signal) for signal in structural.get("complexity_signals") or []),
    ]
    return "\n".join(part for part in parts if part.strip())
