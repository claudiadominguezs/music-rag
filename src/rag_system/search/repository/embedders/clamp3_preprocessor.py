import os
import re
import subprocess
from pathlib import Path

from src.rag_system.search.domain.sheet_music import SheetMusic


class Clamp3Preprocessor:
    """Prepares SheetMusic inputs in the formats expected by CLaMP3."""

    def __init__(
        self,
        *,
        clamp3_root: str | Path,
        python_executable: str | Path = "python",
        source: str | None = None,                     # whether to use ABC or PNG input
        abc_dir: str | Path | None = None,
        prepared_input_dir: str | Path | None = None,  # directory to save prepared inpt files
        timeout_seconds: int = 300,
    ) -> None:
        self._clamp3_root = Path(clamp3_root)
        self._python_executable = str(python_executable)
        self._source = (
            source or os.getenv("MUSIC_EMBEDDING_SOURCE", "abc")
        ).strip().lower()
        self._abc_dir = Path(
            abc_dir or os.getenv("LEADSHEET_ABC_DIR", "data/input/leadsheet_abc")
        )
        self._prepared_input_dir = Path(
            prepared_input_dir
            or os.getenv("CLAMP3_INPUT_DIR", "data/output/clamp3/inputs")
        )
        self._timeout_seconds = timeout_seconds

    @property
    def source(self) -> str:
        return self._source

    @property
    def input_source_label(self) -> str:
        if self._source == "abc":
            return "interleaved_abc"
        return self._source

    def prepare_score(self, sheet_music: SheetMusic) -> Path:
        if self._source == "abc":
            return self._prepare_abc_score(sheet_music)

        if self._source == "png":
            return self._prepare_png_score(sheet_music)

        raise ValueError(
            "MUSIC_EMBEDDING_SOURCE must be 'abc' or 'png'. "
            f"Got: {self._source}"
        )

    def _prepare_abc_score(self, sheet_music: SheetMusic) -> Path:
        score_dir = self._score_work_dir(sheet_music)
        standard_dir = score_dir / "standard_abc"
        interleaved_dir = score_dir / "interleaved_abc"
        standard_dir.mkdir(parents=True, exist_ok=True)

        abc_path = self._write_or_resolve_standard_abc(sheet_music, standard_dir)
        if not abc_path.exists():
            raise FileNotFoundError(f"ABC input not found: {abc_path}")

        self._run_interleaved_abc_preprocessing(
            input_dir=standard_dir,
            output_dir=interleaved_dir,
        )
        return interleaved_dir.resolve()

    def _write_or_resolve_standard_abc(
        self,
        sheet_music: SheetMusic,
        standard_dir: Path,
    ) -> Path:
        if sheet_music.leadsheet.strip():
            path = standard_dir / f"{self._safe_file_stem(sheet_music)}.abc"
            path.write_text(sheet_music.leadsheet, encoding="utf-8")
            return path

        source_path = self._resolve_abc_file(sheet_music)
        target_path = standard_dir / source_path.name
        target_path.write_text(source_path.read_text(encoding="utf-8"), encoding="utf-8")
        return target_path

    def _resolve_abc_file(self, sheet_music: SheetMusic) -> Path:
        title = sheet_music.title.strip()
        if not title:
            raise ValueError("Cannot resolve ABC input without a title or leadsheet")

        expected = self._abc_dir / f"{self._title_to_abc_stem(title)}.abc"
        if expected.exists():
            return expected

        normalized_expected = expected.stem.casefold()
        for candidate in self._abc_dir.glob("*.abc"):
            if candidate.stem.casefold() == normalized_expected:
                return candidate

        raise FileNotFoundError(f"ABC input not found for title: {title}")

    def _prepare_png_score(self, sheet_music: SheetMusic) -> Path:
        score_dir = self._score_work_dir(sheet_music)
        png_dir = score_dir / "png"
        png_dir.mkdir(parents=True, exist_ok=True)

        source_path = self._resolve_png_file(sheet_music)
        target_path = png_dir / source_path.name
        target_path.write_bytes(source_path.read_bytes())
        return png_dir.resolve()

    @staticmethod
    def _resolve_png_file(sheet_music: SheetMusic) -> Path:
        for raw_path in sheet_music.score_page_image_paths:
            path = Path(raw_path)
            if path.exists():
                return path

        raise FileNotFoundError(
            f"PNG input not found for score: {sheet_music.title or sheet_music.youtube_id}"
        )

    def _run_interleaved_abc_preprocessing(
        self,
        *,
        input_dir: Path,
        output_dir: Path,
    ) -> None:
        script_path = self._resolve_interleaved_abc_script_path()
        input_dir = input_dir.resolve()
        output_dir = output_dir.resolve()
        output_dir.mkdir(parents=True, exist_ok=True)

        command = [
            self._python_executable,
            str(script_path),
            str(input_dir),
            str(output_dir),
        ]
        result = subprocess.run(
            command,
            cwd=self._clamp3_root,
            capture_output=True,
            text=True,
            timeout=self._timeout_seconds,
        )

        if result.returncode != 0:
            raise RuntimeError(
                "CLaMP3 ABC preprocessing failed.\n"
                f"Command: {' '.join(command)}\n"
                f"STDOUT:\n{result.stdout}\n"
                f"STDERR:\n{result.stderr}"
            )

        if not any(output_dir.rglob("*.abc")):
            raise FileNotFoundError(
                f"CLaMP3 ABC preprocessing produced no .abc files in {output_dir}"
            )

    def _resolve_interleaved_abc_script_path(self) -> Path:
        candidates = [
            self._clamp3_root / "preprocessing" / "abc" / "batch_interleaved_abc.py",
        ]

        for candidate in candidates:
            if candidate.exists():
                return candidate

        raise FileNotFoundError(
            "Could not find CLaMP3 ABC preprocessing script. Checked: "
            + ", ".join(str(candidate) for candidate in candidates)
        )

    def _score_work_dir(self, sheet_music: SheetMusic) -> Path:
        return (self._prepared_input_dir / self._safe_file_stem(sheet_music)).resolve()

    @staticmethod
    def _title_to_abc_stem(title: str) -> str:
        return "_".join(title.strip().split())

    @staticmethod
    def _safe_file_stem(sheet_music: SheetMusic) -> str:
        value = sheet_music.title or sheet_music.youtube_id or "score"
        cleaned = re.sub(r"\s+", "_", value.strip())
        cleaned = re.sub(r"[^A-Za-z0-9._()!,-]+", "_", cleaned)
        return cleaned.strip("_.-") or "score"
