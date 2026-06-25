from src.rag_system.search.domain.sheet_music import SheetMusic


class TextEmbeddingInputBuilder:
    """Build text inputs used by text embeddings and reranking."""

    def build_embedding_text(self, sheet_music: SheetMusic) -> str:
        base_fields = [
            sheet_music.title,
            ", ".join(sheet_music.artists),
            sheet_music.genre,
            sheet_music.background,
            sheet_music.description,
            sheet_music.scene,
            sheet_music.analysis,
            self._build_enrichment_text(sheet_music),
        ]
        return ". ".join(text.strip() for text in base_fields if text and text.strip())

    def build_reranker_text(self, sheet_music: SheetMusic, mode: str = "default") -> str:
        if mode == "compact":
            return self.build_compact_reranker_text(sheet_music)
        if mode == "embedding":
            return self.build_embedding_text(sheet_music)
        if mode != "default":
            raise ValueError(f"Unsupported reranker text mode: {mode}")

        artists_text = ", ".join(sheet_music.artists)
        instruments_text = ", ".join(sheet_music.instruments)
        style_tags_text = ", ".join(sheet_music.style_tags)

        extra_fields = [
            f"Difficulty: {sheet_music.difficulty}" if sheet_music.difficulty else "",
            (
                f"Difficulty score: {sheet_music.difficulty_score}"
                if sheet_music.difficulty_score is not None
                else ""
            ),
            (
                f"Difficulty reasons: {', '.join(sheet_music.difficulty_reasons)}"
                if sheet_music.difficulty_reasons
                else ""
            ),
            f"Meter: {sheet_music.meter}" if sheet_music.meter else "",
            (
                f"Meter changes: {', '.join(sheet_music.meter_changes)}"
                if sheet_music.meter_changes
                else ""
            ),
            f"Key: {sheet_music.key_signature}" if sheet_music.key_signature else "",
            (
                f"Key changes: {', '.join(sheet_music.key_changes)}"
                if sheet_music.key_changes
                else ""
            ),
            (
                f"Tempo BPM: {sheet_music.tempo_bpm}"
                if sheet_music.tempo_bpm is not None
                else ""
            ),
            f"Tempo: {sheet_music.tempo_category}" if sheet_music.tempo_category else "",
            f"Length: {sheet_music.length_category}" if sheet_music.length_category else "",
            f"Measures: {sheet_music.measure_count}" if sheet_music.measure_count else "",
            (
                f"Unique chords: {sheet_music.unique_chord_count}"
                if sheet_music.unique_chord_count
                else ""
            ),
            (
                f"Chord density: {sheet_music.chord_density}"
                if sheet_music.chord_density is not None
                else ""
            ),
            (
                f"Accidentals: {sheet_music.accidental_count}"
                if sheet_music.accidental_count
                else ""
            ),
            f"Repeats: {sheet_music.repeat_count}" if sheet_music.repeat_count else "",
            (
                f"Complexity signals: {', '.join(sheet_music.complexity_signals)}"
                if sheet_music.complexity_signals
                else ""
            ),
            (
                f"Tuplets: {self._format_tuplets(sheet_music)}"
                if sheet_music.tuplet_type_counts
                else ""
            ),
            f"Instruments: {instruments_text}" if instruments_text else "",
            f"Style tags: {style_tags_text}" if style_tags_text else "",
        ]

        return "\n".join(
            [
                sheet_music.title,
                artists_text,
                sheet_music.genre,
                sheet_music.background,
                sheet_music.description,
                sheet_music.scene,
                sheet_music.analysis,
                *[field for field in extra_fields if field],
            ]
        ).strip()

    def build_compact_reranker_text(self, sheet_music: SheetMusic) -> str:
        artists_text = ", ".join(sheet_music.artists)
        structural_fields = [
            f"Title: {sheet_music.title}" if sheet_music.title else "",
            f"Artists: {artists_text}" if artists_text else "",
            f"Genre: {sheet_music.genre}" if sheet_music.genre else "",
            f"Difficulty: {sheet_music.difficulty}" if sheet_music.difficulty else "",
            (
                f"Difficulty score: {sheet_music.difficulty_score}"
                if sheet_music.difficulty_score is not None
                else ""
            ),
            f"Key: {sheet_music.key_signature}" if sheet_music.key_signature else "",
            f"Meter: {sheet_music.meter}" if sheet_music.meter else "",
            (
                f"Meter changes: {', '.join(sheet_music.meter_changes)}"
                if sheet_music.meter_changes
                else ""
            ),
            (
                f"Key changes: {', '.join(sheet_music.key_changes)}"
                if sheet_music.key_changes
                else ""
            ),
            f"Tempo BPM: {sheet_music.tempo_bpm}"
            if sheet_music.tempo_bpm is not None
            else "",
            f"Tempo: {sheet_music.tempo_category}" if sheet_music.tempo_category else "",
            f"Length: {sheet_music.length_category}" if sheet_music.length_category else "",
            f"Measures: {sheet_music.measure_count}" if sheet_music.measure_count else "",
            (
                f"Unique chords: {sheet_music.unique_chord_count}"
                if sheet_music.unique_chord_count
                else ""
            ),
            (
                f"Chord density: {sheet_music.chord_density}"
                if sheet_music.chord_density is not None
                else ""
            ),
            (
                f"Accidentals: {sheet_music.accidental_count}"
                if sheet_music.accidental_count
                else ""
            ),
            f"Repeats: {sheet_music.repeat_count}" if sheet_music.repeat_count else "",
            (
                f"Complexity signals: {', '.join(sheet_music.complexity_signals)}"
                if sheet_music.complexity_signals
                else ""
            ),
            (
                f"Tuplets: {self._format_tuplets(sheet_music)}"
                if sheet_music.tuplet_type_counts
                else ""
            ),
            "Has lyrics" if sheet_music.has_lyrics else "",
        ]
        descriptive_fields = [
            (
                f"Description: {self._truncate_words(sheet_music.description, 70)}"
                if sheet_music.description
                else ""
            ),
            (
                f"Scene: {self._truncate_words(sheet_music.scene, 55)}"
                if sheet_music.scene
                else ""
            ),
            (
                f"Analysis: {self._truncate_words(sheet_music.analysis, 90)}"
                if sheet_music.analysis
                else ""
            ),
            (
                f"Difficulty reasons: {self._truncate_words(', '.join(sheet_music.difficulty_reasons), 45)}"
                if sheet_music.difficulty_reasons
                else ""
            ),
        ]
        return "\n".join(
            field for field in [*structural_fields, *descriptive_fields] if field
        ).strip()

    def _build_enrichment_text(self, sheet_music: SheetMusic) -> str:
        parts = [
            f"difficulty {sheet_music.difficulty}" if sheet_music.difficulty else "",
            (
                f"difficulty reasons {', '.join(sheet_music.difficulty_reasons)}"
                if sheet_music.difficulty_reasons
                else ""
            ),
            f"meter {sheet_music.meter}" if sheet_music.meter else "",
            (
                f"meter changes {', '.join(sheet_music.meter_changes)}"
                if sheet_music.meter_changes
                else ""
            ),
            f"key {sheet_music.key_signature}" if sheet_music.key_signature else "",
            (
                f"key changes {', '.join(sheet_music.key_changes)}"
                if sheet_music.key_changes
                else ""
            ),
            f"tempo {sheet_music.tempo_category}" if sheet_music.tempo_category else "",
            f"length {sheet_music.length_category}" if sheet_music.length_category else "",
            f"measures {sheet_music.measure_count}" if sheet_music.measure_count else "",
            (
                f"unique chords {sheet_music.unique_chord_count}"
                if sheet_music.unique_chord_count
                else ""
            ),
            (
                f"chord density {sheet_music.chord_density}"
                if sheet_music.chord_density is not None
                else ""
            ),
            (
                f"accidentals {sheet_music.accidental_count}"
                if sheet_music.accidental_count
                else ""
            ),
            f"repeats {sheet_music.repeat_count}" if sheet_music.repeat_count else "",
            (
                f"complexity signals {', '.join(sheet_music.complexity_signals)}"
                if sheet_music.complexity_signals
                else ""
            ),
            (
                f"tuplets {self._format_tuplets(sheet_music)}"
                if sheet_music.tuplet_type_counts
                else ""
            ),
            "has lyrics" if sheet_music.has_lyrics else "",
        ]
        return ", ".join(part for part in parts if part)

    @staticmethod
    def _truncate_words(text: str, max_words: int) -> str:
        words = text.split()
        if len(words) <= max_words:
            return text
        return " ".join(words[:max_words]).rstrip() + "..."

    @staticmethod
    def _format_tuplets(sheet_music: SheetMusic) -> str:
        return ", ".join(
            f"{name}: {count}"
            for name, count in sorted(sheet_music.tuplet_type_counts.items())
        )
