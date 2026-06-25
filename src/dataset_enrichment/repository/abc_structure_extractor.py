from fractions import Fraction
import re
from typing import Any

from src.dataset_enrichment.domain.metadata.structural_metadata import (
    LengthCategory,
    StructuralMetadata,
    TempoCategory,
)
from src.dataset_enrichment.repository.structure_extractor_interface import (
    StructureExtractorInterface,
)


class ABCStructureExtractor(StructureExtractorInterface):
    """Extract objective musical facts from an ABC leadsheet."""

    def extract(self, leadsheet: str) -> StructuralMetadata:
        regex_metadata = self._extract_with_regex(leadsheet)
        music21_metadata = self._extract_with_music21(leadsheet)

        if music21_metadata is None:
            return self._with_derived_fields(regex_metadata)

        parser_used = "mixed" if music21_metadata.parser_used == "music21" else "regex"

        merged = StructuralMetadata(
            meter=music21_metadata.meter or regex_metadata.meter,
            meter_changes=regex_metadata.meter_changes,
            has_meter_changes=regex_metadata.has_meter_changes,
            meter_change_count=regex_metadata.meter_change_count,
            key_signature=music21_metadata.key_signature or regex_metadata.key_signature,
            key_changes=regex_metadata.key_changes,
            has_key_changes=regex_metadata.has_key_changes,
            key_change_count=regex_metadata.key_change_count,
            tempo_bpm=music21_metadata.tempo_bpm or regex_metadata.tempo_bpm,
            tempo_text=regex_metadata.tempo_text or music21_metadata.tempo_text,

            tempo_beat_unit=regex_metadata.tempo_beat_unit,
            duration_quarter_length=(
                music21_metadata.duration_quarter_length
                or regex_metadata.duration_quarter_length
            ),
            estimated_duration_seconds=music21_metadata.estimated_duration_seconds,
            length_category=music21_metadata.length_category,
            has_lyrics=regex_metadata.has_lyrics,
            instruments=regex_metadata.instruments,
            unit_note_length=regex_metadata.unit_note_length,
            measure_count=music21_metadata.measure_count or regex_metadata.measure_count,
            note_count=music21_metadata.note_count or regex_metadata.note_count,
            rest_count=music21_metadata.rest_count or regex_metadata.rest_count,
            chord_symbol_count=regex_metadata.chord_symbol_count,
            unique_chord_count=regex_metadata.unique_chord_count,
            accidental_count=music21_metadata.accidental_count
            or regex_metadata.accidental_count,
            tuplet_count=regex_metadata.tuplet_count or music21_metadata.tuplet_count,
            tuplet_type_counts=regex_metadata.tuplet_type_counts,
            grace_note_count=regex_metadata.grace_note_count,
            repeat_count=regex_metadata.repeat_count,
            midi_programs=regex_metadata.midi_programs,
            parser_used=parser_used,
            parser_warnings=music21_metadata.parser_warnings,
        )

        return self._with_derived_fields(merged)

    def _extract_with_regex(self, leadsheet: str) -> StructuralMetadata:
        tempo_bpm, tempo_beat_unit, tempo_text = self._extract_tempo(leadsheet)

        main_meter = self._extract_header_value(leadsheet, "M") or None
        meter_changes = self._extract_inline_meter_changes(
            leadsheet=leadsheet,
            main_meter=main_meter,
        )
        meter_change_count = self._count_inline_meter_changes(
            leadsheet=leadsheet,
            main_meter=main_meter,
        )
        main_key = self._extract_key_signature(leadsheet) or None
        key_changes = self._extract_inline_key_changes(
            leadsheet=leadsheet,
            main_key=main_key,
        )
        key_change_count = self._count_inline_key_changes(
            leadsheet=leadsheet,
            main_key=main_key,
        )

        body = _strip_non_music_lines(leadsheet)
        chord_symbols = self._extract_chord_symbols(body)
        tuplet_type_counts = self._extract_tuplet_type_counts(body)

        return StructuralMetadata(
            meter=main_meter,
            meter_changes=meter_changes,
            has_meter_changes=bool(meter_changes),
            meter_change_count=meter_change_count,
            key_signature=main_key,
            key_changes=key_changes,
            has_key_changes=bool(key_changes),
            key_change_count=key_change_count,
            tempo_bpm=tempo_bpm,
            tempo_text=tempo_text,
            tempo_beat_unit=tempo_beat_unit,
            has_lyrics=bool(re.search(r"(?m)^[wW]:", leadsheet)),
            instruments=self._extract_instruments_names(leadsheet),
            unit_note_length=self._extract_header_value(leadsheet, "L") or None,
            measure_count=self._count_measures(body),
            note_count=self._count_notes(body),
            rest_count=self._count_rests(body),
            chord_symbol_count=len(chord_symbols),
            unique_chord_count=len(set(chord_symbols)),
            accidental_count=self._count_accidentals(body),
            tuplet_count=sum(tuplet_type_counts.values()),
            tuplet_type_counts=tuplet_type_counts,
            grace_note_count=self._count_grace_notes(body),
            repeat_count=self._count_repeats(body),
            midi_programs=self._extract_midi_programs(leadsheet),
            parser_used="regex",
        )

    def _extract_with_music21(self, leadsheet: str) -> StructuralMetadata | None:
        try:
            from music21 import chord, converter, duration, key, meter, note, stream, tempo
        except Exception as exc:
            return StructuralMetadata(
                parser_used="regex",
                parser_warnings=[f"music21 unavailable: {exc}"],
            )

        try:
            parsed_score = converter.parseData(leadsheet, format="abc")
            flat = parsed_score.recurse()

            time_signature = flat.getElementsByClass(meter.TimeSignature).first()
            key_object = flat.getElementsByClass(key.Key).first()
            if key_object is None:
                key_object = flat.getElementsByClass(key.KeySignature).first()
            tempo_mark = flat.getElementsByClass(tempo.MetronomeMark).first()

            notes = list(flat.getElementsByClass(note.Note))
            rests = list(flat.getElementsByClass(note.Rest))
            chords = list(flat.getElementsByClass(chord.Chord))
            measures = list(flat.getElementsByClass(stream.Measure))

            accidental_count = 0
            tuplet_count = 0
            grace_note_count = 0

            for element in [*notes, *chords]:
                pitches = element.pitches if isinstance(element, chord.Chord) else [element.pitch]

                accidental_count += sum(
                    1 for pitch in pitches if pitch.accidental is not None
                )
                tuplet_count += len(element.duration.tuplets)

                if element.duration.type == "zero" or isinstance(
                    element.duration,
                    duration.GraceDuration,
                ):
                    grace_note_count += 1

            duration_quarter_length = self._as_float(
                getattr(parsed_score.duration, "quarterLength", None)
            )
            tempo_bpm = self._as_int(getattr(tempo_mark, "number", None))
            if tempo_bpm is not None and not self._is_plausible_tempo_bpm(tempo_bpm):
                tempo_bpm = None

            tempo_text = self._format_music21_tempo_text(tempo_mark)

            estimated_seconds = self._estimate_duration_seconds(
                duration_quarter_length=duration_quarter_length,
                tempo_bpm=tempo_bpm,
                tempo_beat_unit=None,
            )

            return StructuralMetadata(
                meter=getattr(time_signature, "ratioString", None),
                key_signature=self._format_music21_key(key_object),
                tempo_bpm=tempo_bpm,
                tempo_text=tempo_text,
                duration_quarter_length=duration_quarter_length,
                estimated_duration_seconds=estimated_seconds,
                length_category=self._classify_length(
                    estimated_duration_seconds=estimated_seconds,
                    duration_quarter_length=duration_quarter_length,
                ),
                accidental_count=accidental_count,
                tuplet_count=tuplet_count,
                grace_note_count=grace_note_count,
                note_count=len(notes) + len(chords),
                rest_count=len(rests),
                measure_count=len(measures),
                parser_used="music21",
            )

        except Exception as exc:
            return StructuralMetadata(
                parser_used="regex",
                parser_warnings=[f"music21 parse failed: {exc}"],
            )

    def _with_derived_fields(self, metadata: StructuralMetadata) -> StructuralMetadata:
        estimated_seconds = metadata.estimated_duration_seconds

        if estimated_seconds is None:
            estimated_seconds = self._estimate_duration_seconds(
                duration_quarter_length=metadata.duration_quarter_length,
                tempo_bpm=metadata.tempo_bpm,
                tempo_beat_unit=metadata.tempo_beat_unit,
            )

        length_category = metadata.length_category or self._classify_length(
            estimated_duration_seconds=estimated_seconds,
            duration_quarter_length=metadata.duration_quarter_length,
            measure_count=metadata.measure_count,
        )
        tempo_category = self._classify_tempo(
            metadata.tempo_bpm,
            metadata.tempo_text,
        )
        note_density = self._density(
            metadata.note_count,
            metadata.measure_count,
        )
        chord_density = self._density(
            metadata.chord_symbol_count,
            metadata.measure_count,
        )

        derived = metadata.model_copy(
            update={
                "estimated_duration_seconds": estimated_seconds,
                "length_category": length_category,
                "tempo_category": tempo_category,
                "note_density": note_density,
                "chord_density": chord_density,
            }
        )

        return derived.model_copy(
            update={
                "complexity_signals": self._build_complexity_signals(derived),
            }
        )

    @staticmethod
    def _extract_header_values(leadsheet: str, header: str) -> list[str]:
        values = [
            match.group(1).strip()
            for match in re.finditer(rf"(?m)^{header}:(.+)$", leadsheet)
        ]
        return [value for value in values if value]

    def _extract_header_value(self, leadsheet: str, header: str) -> str:
        values = self._extract_header_values(leadsheet, header)
        return values[0] if values else ""

    @staticmethod
    def _extract_inline_meter_changes(
            leadsheet: str,
            main_meter: str | None,
    ) -> list[str]:
        meters = [
            match.group(1).strip()
            for match in re.finditer(r"\[M:\s*([^\]\s]+)\s*\]", leadsheet)
        ]

        result: list[str] = []
        seen: set[str] = set()

        for meter in meters:
            if not meter:
                continue

            if main_meter and meter == main_meter:
                continue

            if meter in seen:
                continue

            seen.add(meter)
            result.append(meter)

        return result

    @staticmethod
    def _count_inline_meter_changes(
            leadsheet: str,
            main_meter: str | None,
    ) -> int:
        current_meter = main_meter
        change_count = 0

        for match in re.finditer(r"\[M:\s*([^\]\s]+)\s*\]", leadsheet):
            next_meter = match.group(1).strip()

            if not next_meter:
                continue

            if current_meter is None:
                current_meter = next_meter
                continue

            if next_meter != current_meter:
                change_count += 1
                current_meter = next_meter

        return change_count

    def _extract_key_signature(self, leadsheet: str) -> str:
        raw_key = self._extract_header_value(leadsheet, "K")
        return _normalize_abc_key(raw_key) or ""

    @staticmethod
    def _extract_inline_key_changes(
            leadsheet: str,
            main_key: str | None,
    ) -> list[str]:
        keys = [
            _normalize_abc_key(match.group(1).strip())
            for match in re.finditer(r"\[K:\s*([^\]\s]+)[^\]]*\]", leadsheet)
        ]

        result: list[str] = []
        seen: set[str] = set()

        for key in keys:
            if not key:
                continue

            if main_key and key == main_key:
                continue

            if key in seen:
                continue

            seen.add(key)
            result.append(key)

        return result

    @staticmethod
    def _count_inline_key_changes(
            leadsheet: str,
            main_key: str | None,
    ) -> int:
        current_key = main_key
        change_count = 0

        for match in re.finditer(r"\[K:\s*([^\]\s]+)[^\]]*\]", leadsheet):
            next_key = _normalize_abc_key(match.group(1).strip())

            if not next_key:
                continue

            if current_key is None:
                current_key = next_key
                continue

            if next_key != current_key:
                change_count += 1
                current_key = next_key

        return change_count

    def _extract_tempo(self, leadsheet: str) -> tuple[int | None, str | None, str | None]:
        raw_tempo = self._extract_header_value(leadsheet, "Q")

        if raw_tempo:
            equals_match = re.search(
                r"(?P<unit>\d+/\d+)?\s*=\s*(?P<bpm>\d+)",
                raw_tempo,
            )
            if equals_match:
                bpm = int(equals_match.group("bpm"))
                unit = equals_match.group("unit") or "1/4"

                if not self._is_plausible_tempo_bpm(bpm):
                    return None, None, None

                return bpm, unit, raw_tempo.strip()

            numeric_match = re.search(r"\b(\d+)\b", raw_tempo)
            if numeric_match:
                bpm = int(numeric_match.group(1))

                if not self._is_plausible_tempo_bpm(bpm):
                    return None, None, None

                return bpm, "1/4", raw_tempo.strip()

            return None, None, raw_tempo.strip()

        tempo_text = self._extract_tempo_text_from_annotations(leadsheet)
        return None, None, tempo_text

    @staticmethod
    def _is_plausible_tempo_bpm(value: int) -> bool:
        return 20 <= value <= 300


    @staticmethod
    def _extract_tempo_text_from_annotations(leadsheet: str) -> str | None:
        tempo_words = (
            "slow",
            "slowly",
            "adagio",
            "largo",
            "andante",
            "moderato",
            "allegro",
            "presto",
            "fast",
            "quick",
            "rit",
            "rall",
            "accel",
            "tempo",
        )

        for match in re.finditer(r'"(?:\^|_)?([^"]+)"', leadsheet):
            text = match.group(1).strip()
            if any(word in text.lower() for word in tempo_words):
                return text

        return None

    @staticmethod
    def _format_music21_tempo_text(tempo_mark: Any) -> str | None:
        if tempo_mark is None:
            return None

        text = getattr(tempo_mark, "text", None)
        if text:
            return str(text)

        number = getattr(tempo_mark, "number", None)
        if number is not None:
            bpm = int(round(float(number)))
            if not ABCStructureExtractor._is_plausible_tempo_bpm(bpm):
                return None
            return f"{bpm}"

        return None

    @staticmethod
    def _extract_instruments_names(leadsheet: str) -> list[str]:
        voices: list[str] = []

        for match in re.finditer(r"(?m)^V:([^\n]+)$", leadsheet):
            raw_voice = match.group(1).strip()
            name_match = re.search(r'nm="([^"]+)"', raw_voice)
            voice = name_match.group(1) if name_match else raw_voice.split()[0]
            normalized_voice = _normalize_voice_name(voice)
            if normalized_voice:
                voices.append(normalized_voice)

        return _dedupe(voices)

    @staticmethod
    def _extract_midi_programs(leadsheet: str) -> list[int]:
        programs: list[int] = []

        for match in re.finditer(r"(?m)^%%MIDI\s+program\s+(\d+)", leadsheet):
            programs.append(int(match.group(1)))

        return list(dict.fromkeys(programs))

    @staticmethod
    def _extract_chord_symbols(body: str) -> list[str]:
        chord_symbols: list[str] = []

        for raw_symbol in re.findall(r'"([^"]+)"', body):
            chord_symbol = _normalize_chord_annotation(raw_symbol)
            if chord_symbol is None:
                continue
            chord_symbols.append(chord_symbol.lower())

        return chord_symbols

    @staticmethod
    def _count_accidentals(body: str) -> int:
        return len(re.findall(r"[\^_=]", _remove_non_note_annotations(body)))


    @staticmethod
    def _extract_tuplet_type_counts(body: str) -> dict[str, int]:
        names = {
            2: "duplet",
            3: "triplet",
            4: "quadruplet",
            5: "quintuplet",
            6: "sextuplet",
            7: "septuplet",
            8: "octuplet",
            9: "nonuplet",
        }

        counts: dict[str, int] = {}

        for match in re.finditer(r"\((\d)", body):
            number = int(match.group(1))
            name = names.get(number, f"{number}-tuplet")
            counts[name] = counts.get(name, 0) + 1

        return counts

    @staticmethod
    def _count_grace_notes(body: str) -> int:
        grace_groups = re.findall(r"\{([^}]+)\}", body)
        return sum(len(re.findall(r"[A-Ga-g]", group)) for group in grace_groups)

    @staticmethod
    def _count_notes(body: str) -> int:
        cleaned = _remove_non_note_annotations(body)
        return len(re.findall(r"[A-Ga-g]", cleaned))

    @staticmethod
    def _count_rests(body: str) -> int:
        cleaned = _remove_non_note_annotations(body)
        return len(re.findall(r"[xz]", cleaned))

    @staticmethod
    def _count_measures(body: str) -> int:
        return len(re.findall(r"(?<!\|)\|(?!\|)", body))

    @staticmethod
    def _count_repeats(body: str) -> int:
        return len(re.findall(r":\||\|:", body))

    @staticmethod
    def _format_music21_key(key_object: Any) -> str | None:
        if key_object is None:
            return None

        tonic = getattr(key_object, "tonic", None)
        mode = getattr(key_object, "mode", None)

        if tonic is not None and mode:
            return _normalize_abc_key(f"{tonic.name} {mode}")

        name = getattr(key_object, "name", None)
        return _normalize_abc_key(str(name)) if name else None

    @staticmethod
    def _estimate_duration_seconds(
        *,
        duration_quarter_length: float | None,
        tempo_bpm: int | None,
        tempo_beat_unit: str | None,
    ) -> float | None:
        if duration_quarter_length is None or tempo_bpm is None:
            return None

        beat_quarter_length = _abc_fraction_to_quarter_length(tempo_beat_unit) or 1.0
        seconds = duration_quarter_length * 60 / (tempo_bpm * beat_quarter_length)
        return round(seconds, 2)

    @staticmethod
    def _classify_tempo(
        tempo_bpm: int | None,
        tempo_text: str | None = None,
    ) -> TempoCategory | None:
        if tempo_bpm is not None:
            if tempo_bpm < 76:
                return "slow"
            if tempo_bpm > 120:
                return "fast"
            return "moderate"

        if tempo_text:
            normalized = tempo_text.lower()

            if any(word in normalized for word in ("slow", "slowly", "adagio", "largo")):
                return "slow"

            if any(word in normalized for word in ("fast", "quick", "allegro", "presto")):
                return "fast"

            if any(word in normalized for word in ("moderato", "andante")):
                return "moderate"

        return None

    @staticmethod
    def _classify_length(
        *,
        estimated_duration_seconds: float | None,
        duration_quarter_length: float | None = None,
        measure_count: int = 0,
    ) -> LengthCategory | None:
        if estimated_duration_seconds is not None:
            if estimated_duration_seconds < 90:
                return "short"
            if estimated_duration_seconds <= 240:
                return "medium"
            return "long"

        if duration_quarter_length is not None:
            if duration_quarter_length < 64:
                return "short"
            if duration_quarter_length <= 192:
                return "medium"
            return "long"

        if measure_count:
            if measure_count < 24:
                return "short"
            if measure_count <= 64:
                return "medium"
            return "long"

        return None

    @staticmethod
    def _density(count: int, measure_count: int) -> float | None:
        if measure_count <= 0:
            return None
        return round(count / measure_count, 3)

    @staticmethod
    def _build_complexity_signals(metadata: StructuralMetadata) -> list[str]:
        signals: list[str] = []

        if metadata.meter and metadata.meter not in {"2/2", "2/4", "3/4", "4/4", "6/8", "C"}:
            signals.append(f"less common meter: {metadata.meter}")

        if metadata.has_meter_changes and metadata.meter_changes:
            signals.append(
                f"meter changes: {', '.join(metadata.meter_changes)}"
            )
        if metadata.has_key_changes and metadata.key_changes:
            signals.append(
                f"key changes: {', '.join(metadata.key_changes)}"
            )

        if metadata.tempo_bpm and metadata.tempo_bpm >= 150:
            signals.append("fast tempo")

        if metadata.tempo_text and metadata.tempo_category:
            signals.append(f"tempo text suggests {metadata.tempo_category}: {metadata.tempo_text}")

        if metadata.unique_chord_count >= 18:
            signals.append("large harmonic vocabulary")

        if metadata.chord_density is not None and metadata.chord_density >= 0.75:
            signals.append("frequent chord changes")

        if metadata.accidental_count >= 20:
            signals.append("many accidentals")

        if metadata.tuplet_type_counts:
            readable = ", ".join(
                f"{name}: {count}"
                for name, count in metadata.tuplet_type_counts.items()
            )
            signals.append(f"tuplets present: {readable}")
        elif metadata.tuplet_count >= 5:
            signals.append("tuplets present")

        if metadata.grace_note_count > 0:
            signals.append("grace notes present")

        if metadata.instruments and len(metadata.instruments) > 1:
            signals.append("multiple instruments")

        if metadata.length_category == "long":
            signals.append("long form")

        return signals

    @staticmethod
    def _as_int(value: object) -> int | None:
        if value is None:
            return None

        try:
            return int(round(float(value)))
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _as_float(value: object) -> float | None:
        if value is None:
            return None

        try:
            return round(float(value), 4)
        except (TypeError, ValueError):
            return None


def _strip_non_music_lines(leadsheet: str) -> str:
    lines: list[str] = []

    for line in leadsheet.splitlines():
        if re.match(r"^[A-Z]:", line):
            continue
        if line.startswith("%%"):
            continue
        if re.match(r"^[wW]:", line):
            continue
        lines.append(line)

    return "\n".join(lines)


def _remove_non_note_annotations(body: str) -> str:
    cleaned = re.sub(r'"[^"]+"', "", body)
    cleaned = re.sub(r"\{[^}]+\}", "", cleaned)
    cleaned = re.sub(r"![^!]+!", "", cleaned)
    cleaned = re.sub(r"\+[^+]+\+", "", cleaned)
    return cleaned


def _normalize_chord_annotation(raw_symbol: str) -> str | None:
    symbol = raw_symbol.strip()
    if not symbol:
        return None

    has_position_prefix = symbol.startswith(("^", "_", "<", ">"))
    symbol = symbol.lstrip("^_<>").strip()
    if not symbol:
        return None

    if _looks_like_chord_symbol(symbol, allow_bare_root=not has_position_prefix):
        return symbol

    return None


def _looks_like_chord_symbol(symbol: str, *, allow_bare_root: bool = True) -> bool:
    if not symbol or re.search(r"\s", symbol):
        return False

    # A/B/C/etc. above the staff are often section markers, not harmony.
    # Unprefixed bare chords still follow the older extraction path.
    if re.fullmatch(r"[A-Ga-g]", symbol):
        return allow_bare_root

    root = r"[A-Ga-g](?:#|b|-)?"
    quality = (
        r"(?:"
        r"m|min|maj|M|dim|aug|sus|add|"
        r"[-+]|"
        r"\d+|"
        r"\([#b+\-]?\d+\)|"
        r"[#b+\-]\d+"
        r")"
    )
    suffix = (
        r"(?:"
        r"m|min|maj|M|dim|aug|sus|add|"
        r"[-+]|"
        r"\d+|"
        r"\([#b+\-]?\d+\)|"
        r"[#b+\-]\d+"
        r")*"
    )
    bass = rf"(?:/{root})?"

    if re.fullmatch(rf"{root}(?:{quality}{suffix})?{bass}", symbol):
        return True

    return False


def _normalize_abc_key(raw_key: str | None) -> str | None:
    if not raw_key:
        return None

    parts = raw_key.strip().split()
    if not parts:
        return None

    tonic = _normalize_key_tonic(parts[0])
    mode = parts[1].lower() if len(parts) > 1 else ""

    # ABC commonly encodes minor as K:Am, K:Bbm, etc.
    if tonic.endswith("m") and len(tonic) > 1:
        return tonic

    if mode in {"minor", "min", "m", "aeolian"}:
        return f"{tonic}m"

    # Major is the default in ABC.
    return tonic


def _normalize_key_tonic(raw_tonic: str) -> str:
    tonic = raw_tonic.strip()
    if not tonic:
        return tonic

    is_minor = tonic.endswith("m") and len(tonic) > 1
    base = tonic[:-1] if is_minor else tonic
    base = base.replace("-", "b")
    base = base.replace("♭", "b")
    base = base.replace("#", "#")

    return f"{base}m" if is_minor else base



def _normalize_voice_name(raw_voice: str | None) -> str | None:
    if not raw_voice:
        return None

    voice = raw_voice.strip().strip('"').lower()
    if not voice:
        return None

    technical_names = {"1", "voice", "v", "v1", "default"}
    if voice in technical_names:
        return None

    return voice

def _abc_fraction_to_quarter_length(value: str | None) -> float | None:
    if not value:
        return None

    try:
        fraction = Fraction(value.strip())
    except (ValueError, ZeroDivisionError):
        return None

    return float(fraction / Fraction(1, 4))


def _dedupe(values) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []

    for value in values:
        key = str(value).strip().lower()
        if not key or key in seen:
            continue

        seen.add(key)
        result.append(key)

    return result
