from src.rag_system.generation.domain.context import Context


def build_rag_context_prompt(context: Context) -> str:
    if context.is_empty():
        return "No relevant sheet music was retrieved."

    text_docs: list[str] = []
    for index, document in enumerate(context.documents, start=1):
        sheet_music = document.sheet_music
        artists = ", ".join(sheet_music.artists)

        fields: list[str] = [
            f"[{index}]",
            f"ID: {document.document_id}",
            f"Title: {sheet_music.title}",
            f"Artists: {artists}",
        ]

        _append_field(fields, "Genre", sheet_music.genre)
        _append_field(fields, "Difficulty", sheet_music.difficulty)
        _append_field(fields, "Difficulty score", sheet_music.difficulty_score)
        _append_field(fields, "Meter", sheet_music.meter)
        _append_field(fields, "Key signature", sheet_music.key_signature)
        _append_field(fields, "Tempo", sheet_music.tempo_bpm or sheet_music.tempo_category)
        _append_field(fields, "Length", sheet_music.length_category)
        _append_field(fields, "Description", sheet_music.description)
        _append_field(fields, "Scene", sheet_music.scene)
        _append_field(fields, "Analysis", sheet_music.analysis)
        if sheet_music.complexity_signals:
            fields.append(
                "Complexity signals: "
                + ", ".join(sheet_music.complexity_signals)
            )

        text_docs.append("\n".join(fields))

    return "\n\n---------------------\n\n".join(text_docs)


def _append_field(fields: list[str], label: str, value: object) -> None:
    if value is not None and value != "":
        fields.append(f"{label}: {value}")
