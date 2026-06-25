import re

from src.rag_system.splitter.domain.abc_measure import ABCMeasure
from src.rag_system.splitter.domain.sheet_music_chunk import SheetMusicChunk
from src.rag_system.splitter.domain.sheet_music_splitter_input import SheetMusicSourceFormat, SheetMusicSplitterInput
from src.rag_system.splitter.repository.sheet_music_splitter_interface import SheetMusicSplitterInterface


class ABCSplitter(SheetMusicSplitterInterface):

    def __init__(
        self,
        *,
        chunk_size_measures: int = 16,
        overlap_measures: int = 2,
        min_chunk_measures: int | None = None,
    ) -> None:
        if chunk_size_measures <= 0:
            raise ValueError("chunk_size_measures must be positive")

        if overlap_measures < 0:
            raise ValueError("overlap_measures cannot be negative")

        if overlap_measures >= chunk_size_measures:
            raise ValueError("overlap_measures must be smaller than chunk_size_measures")

        self.chunk_size_measures = chunk_size_measures
        self.overlap_measures = overlap_measures
        self.min_chunk_measures = min_chunk_measures or max(1, chunk_size_measures // 2)

    def split(self, score_input: SheetMusicSplitterInput) -> list[SheetMusicChunk]:
        if score_input.input_format != SheetMusicSourceFormat.ABC:
            raise ValueError("ABCSplitter only supports ABC input")

        leadsheet = str(score_input.content or "")
        headers = self._extract_headers(leadsheet)
        measures = self._extract_measures(leadsheet, headers=headers)

        if not measures:
            return []

        ranges = self._build_chunk_ranges(
            measure_count=len(measures),
            chunk_size=self.chunk_size_measures,
            overlap=self.overlap_measures,
            min_chunk_size=self.min_chunk_measures,
        )

        chunks: list[SheetMusicChunk] = []

        for chunk_index, (start, end) in enumerate(ranges, start=1):
            selected = measures[start:end]

            chunks.append(
                self._build_chunk(
                    score_input=score_input,
                    headers=headers,
                    selected=selected,
                    chunk_index=chunk_index,
                )
            )

        return chunks

    def _extract_measures(
        self,
        leadsheet: str,
        *,
        headers: dict[str, list[str]],
    ) -> list[ABCMeasure]:
        body_lines = self._extract_music_body_lines(leadsheet)

        active_meter = self._first_header(headers, "M")
        active_key = self._normalize_key(self._first_header(headers, "K"))

        measures: list[ABCMeasure] = []
        measure_number = 0

        for line in body_lines:
            for raw_measure in self._split_abc_measures(line):
                measure_text = raw_measure.strip()

                if not measure_text:
                    continue

                inline_meter = self._last_inline_value(measure_text, "M")
                inline_key = self._last_inline_value(measure_text, "K")

                starts_meter_change = inline_meter is not None
                starts_key_change = inline_key is not None

                tempo_annotations = self._extract_tempo_annotations(measure_text)
                starts_tempo_change = bool(tempo_annotations)

                if inline_meter:
                    active_meter = inline_meter

                if inline_key:
                    active_key = self._normalize_key(inline_key)

                if not self._looks_like_musical_measure(measure_text):
                    continue

                measure_number += 1

                measures.append(
                    ABCMeasure(
                        text=measure_text,
                        number=measure_number,
                        active_meter=active_meter,
                        active_key=active_key,
                        starts_meter_change=starts_meter_change,
                        starts_key_change=starts_key_change,
                        tempo_annotations=tempo_annotations,
                        starts_tempo_change=starts_tempo_change,
                    )
                )

        return measures

    def _build_chunk(
        self,
        *,
        score_input: SheetMusicSplitterInput,
        headers: dict[str, list[str]],
        selected: list[ABCMeasure],
        chunk_index: int,
    ) -> SheetMusicChunk:
        start_measure = selected[0].number
        end_measure = selected[-1].number

        abc_chunk = self._build_abc_chunk(
            score_input=score_input,
            headers=headers,
            selected=selected,
            chunk_index=chunk_index,
        )

        return SheetMusicChunk(
            chunk_id=f"{score_input.score_id}_chunk_{chunk_index:03d}",
            parent_id=score_input.score_id,
            title=score_input.title,
            artists=score_input.artists,
            chunk_index=chunk_index,
            input_format=SheetMusicSourceFormat.ABC,
            content=abc_chunk,
            text_for_search=self._build_text_for_search(
                score_input=score_input,
                selected=selected,
            ),
            start_measure=start_measure,
            end_measure=end_measure,
        )

    def _build_abc_chunk(
        self,
        *,
        score_input: SheetMusicSplitterInput,
        headers: dict[str, list[str]],
        selected: list[ABCMeasure],
        chunk_index: int,
    ) -> str:
        first_measure = selected[0]

        unit_note_length = self._first_header(headers, "L") or "1/8"
        meter = first_measure.active_meter or self._first_header(headers, "M") or "4/4"
        key = (
            first_measure.active_key
            or self._normalize_key(self._first_header(headers, "K"))
            or "C"
        )
        composer = self._first_header(headers, "C")
        rhythm = self._first_header(headers, "R")
        voices = headers.get("V", [])
        midi_directives = headers.get("%%MIDI", [])

        lines = [
            "X:1",
            f"T:{score_input.title} - chunk {chunk_index}",
        ]

        if composer:
            lines.append(f"C:{composer}")

        if rhythm:
            lines.append(f"R:{rhythm}")

        lines.extend(
            [
                f"L:{unit_note_length}",
                f"M:{meter}",
                f"K:{key}",
            ]
        )

        for voice in voices:
            lines.append(f"V:{voice}")

        for directive in midi_directives:
            lines.append(f"%%MIDI {directive}")

        lines.append(
            self._wrap_measures(
                [measure.text for measure in selected],
                measures_per_line=4,
            )
        )

        return "\n".join(lines).strip() + "\n"

    def _build_text_for_search(
        self,
        *,
        score_input: SheetMusicSplitterInput,
        selected: list[ABCMeasure],
    ) -> str:
        start_measure = selected[0].number
        end_measure = selected[-1].number

        meters = sorted(
            {
                " ".join(measure.active_meter.split())
                for measure in selected
                if measure.active_meter
            }
        )

        keys = sorted(
            {
                " ".join(measure.active_key.split())
                for measure in selected
                if measure.active_key
            }
        )
        tempo_annotations = sorted(
            {
                annotation
                for measure in selected
                for annotation in measure.tempo_annotations
            }
        )

        flags: list[str] = []

        if any(measure.starts_meter_change for measure in selected):
            flags.append("contains meter changes")

        if any(measure.starts_key_change for measure in selected):
            flags.append("contains key changes")

        if any(measure.starts_tempo_change for measure in selected):
            flags.append("contains tempo annotations")

        return ". ".join(
            part
            for part in [
                score_input.title,
                ", ".join(score_input.artists),
                f"measures {start_measure}-{end_measure}",
                f"meters {', '.join(meters)}" if meters else "",
                f"keys {', '.join(keys)}" if keys else "",
                f"tempo annotations {', '.join(tempo_annotations)}"
                if tempo_annotations
                else "",
                ", ".join(flags),
            ]
            if part
        )

    @staticmethod
    def _build_chunk_ranges(
        measure_count: int,
        *,
        chunk_size: int,
        overlap: int,
        min_chunk_size: int | None = None,
    ) -> list[tuple[int, int]]:
        if measure_count <= 0:
            return []

        if chunk_size <= 0:
            raise ValueError("chunk_size must be positive")

        if overlap < 0:
            raise ValueError("overlap cannot be negative")

        if overlap >= chunk_size:
            raise ValueError("overlap must be smaller than chunk_size")

        if measure_count <= chunk_size:
            return [(0, measure_count)]

        min_chunk_size = min_chunk_size or max(1, chunk_size // 2)
        step = chunk_size - overlap

        ranges: list[tuple[int, int]] = []
        start = 0

        while start < measure_count:
            end = min(start + chunk_size, measure_count)
            remaining = measure_count - end

            if remaining > 0 and remaining < min_chunk_size:
                end = measure_count

            ranges.append((start, end))

            if end >= measure_count:
                break

            start += step

        return ranges

    @staticmethod
    def _extract_headers(leadsheet: str) -> dict[str, list[str]]:
        headers: dict[str, list[str]] = {}

        for raw_line in leadsheet.splitlines():
            line = raw_line.strip()

            if not line:
                continue

            midi_match = re.match(r"^%%MIDI\s+(.+)$", line)
            if midi_match:
                headers.setdefault("%%MIDI", []).append(midi_match.group(1).strip())
                continue

            header_match = re.match(r"^([A-Z]):(.+)$", line)
            if header_match:
                header_name = header_match.group(1)
                header_value = header_match.group(2).strip()

                if header_name == "V":
                    voice_id = header_value.split()[0] if header_value.split() else ""
                    existing_voice_ids = {
                        voice.split()[0]
                        for voice in headers.get("V", [])
                        if voice.split()
                    }

                    if voice_id in existing_voice_ids:
                        continue

                headers.setdefault(header_name, []).append(header_value)

        return headers

    @staticmethod
    def _extract_music_body_lines(leadsheet: str) -> list[str]:
        lines: list[str] = []

        for raw_line in leadsheet.splitlines():
            line = raw_line.strip()

            if not line:
                continue

            if re.match(r"^[A-Z]:", line):
                continue

            if line.startswith("%%"):
                continue

            if re.match(r"^[wW]:", line):
                continue

            lines.append(line)

        return lines

    @staticmethod
    def _split_abc_measures(line: str) -> list[str]:
        measures: list[str] = []
        current: list[str] = []

        in_quote = False
        brace_depth = 0
        bracket_depth = 0

        for char in line:
            current.append(char)

            if char == '"':
                in_quote = not in_quote
                continue

            if in_quote:
                continue

            if char == "{":
                brace_depth += 1
                continue

            if char == "}":
                brace_depth = max(0, brace_depth - 1)
                continue

            if char == "[":
                bracket_depth += 1
                continue

            if char == "]":
                bracket_depth = max(0, bracket_depth - 1)
                continue

            if char == "|" and brace_depth == 0 and bracket_depth == 0:
                measures.append("".join(current).strip())
                current = []

        if current:
            measures.append("".join(current).strip())

        return [measure for measure in measures if measure]

    @staticmethod
    def _first_header(headers: dict[str, list[str]], key: str) -> str | None:
        values = headers.get(key) or []
        return values[0] if values else None

    @staticmethod
    def _last_inline_value(text: str, field: str) -> str | None:
        matches = re.findall(rf"\[{field}:([^\]]+)\]", text)

        if not matches:
            return None

        return matches[-1].strip().split()[0]

    @staticmethod
    def _normalize_key(value: str | None) -> str | None:
        if not value:
            return None

        raw = " ".join(value.strip().split())
        first = raw.split()[0]

        if "minor" in raw.lower():
            return f"{first[0].upper()}{first[1:].replace('minor', '').strip()}m"

        return first

    @staticmethod
    def _looks_like_musical_measure(text: str) -> bool:
        cleaned = re.sub(r'"[^"]*"', "", text)
        cleaned = re.sub(r"\[[MK]:[^\]]+\]", "", cleaned)

        return bool(re.search(r"[A-Ga-gxz]", cleaned))

    @staticmethod
    def _extract_tempo_annotations(text: str) -> tuple[str, ...]:
        tempo_words = (
            "rit",
            "rit.",
            "ritard",
            "ritardando",
            "rall",
            "rall.",
            "rallentando",
            "accel",
            "accel.",
            "accelerando",
            "a tempo",
            "tempo",
            "slow",
            "slowly",
            "adagio",
            "largo",
            "andante",
            "moderato",
            "allegro",
            "presto",
        )

        annotations: list[str] = []

        for match in re.finditer(r'"(?:\^|_)?([^"]+)"', text):
            annotation = match.group(1).strip()
            lowered = annotation.lower()

            if any(word in lowered for word in tempo_words):
                annotations.append(annotation)

        for match in re.finditer(r"\[Q:([^\]]+)\]", text):
            annotations.append(match.group(1).strip())

        return tuple(dict.fromkeys(annotations))

    @staticmethod
    def _wrap_measures(
        measures: list[str],
        *,
        measures_per_line: int = 4,
    ) -> str:
        lines: list[str] = []

        for index in range(0, len(measures), measures_per_line):
            lines.append(" ".join(measures[index : index + measures_per_line]))

        return "\n".join(lines)