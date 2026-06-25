import subprocess
import tempfile
from pathlib import Path

import numpy as np

from src.rag_system.search.domain.sheet_music import SheetMusic
from src.rag_system.search.repository.embedders.clamp3_preprocessor import Clamp3Preprocessor
from src.rag_system.search.repository.embedders.musical_embedder import MusicalEmbedder


def is_clamp3_available(clamp3_root: str | Path | None) -> bool:
    """Return whether the external CLaMP3 extraction script is available."""
    if not clamp3_root:
        return False

    root = Path(clamp3_root).expanduser()
    return (root / "code" / "extract_clamp3.py").is_file()


class Clamp3MusicEmbedder(MusicalEmbedder):

    def __init__(
        self,
        *,
        clamp3_root: str | Path,
        python_executable: str | Path = "python",
        model_name: str = "clamp3",
        vector_size: int = 768,
        normalize: bool = True,
        timeout_seconds: int = 900,
        preprocessor: Clamp3Preprocessor | None = None,
    ) -> None:
        self._clamp3_root = Path(clamp3_root)
        self._python_executable = str(python_executable)
        self._model_name = model_name
        self._vector_size = vector_size
        self._normalize = normalize
        self._timeout_seconds = timeout_seconds
        self._preprocessor = preprocessor or Clamp3Preprocessor(
            clamp3_root=self._clamp3_root,
            python_executable=self._python_executable,
            timeout_seconds=self._timeout_seconds,
        )
        self._query_cache: dict[str, np.ndarray] = {}

    @property
    def vector_size(self) -> int:
        return self._vector_size

    @property
    def model_name(self) -> str:
        return self._model_name

    @property
    def clamp3_root(self) -> Path:
        return self._clamp3_root

    @property
    def score_input_source(self) -> str:
        return self._preprocessor.input_source_label

    def embed_query(self, query: str) -> np.ndarray | None:
        cleaned = query.strip()
        if not cleaned:
            return None

        cached = self._query_cache.get(cleaned)
        if cached is not None:
            return cached.copy()

        with tempfile.TemporaryDirectory(prefix="clamp3_query_") as tmp:
            input_dir = Path(tmp) / "input"
            output_dir = Path(tmp) / "output"
            input_dir.mkdir()
            (input_dir / "query.txt").write_text(cleaned, encoding="utf-8")

            vector = self._embed_preprocessed_dir(
                input_dir=input_dir,
                output_dir=output_dir,
            )
            self._query_cache[cleaned] = vector.copy()
            return vector

    def embed_score(self, sheet_music: SheetMusic) -> np.ndarray | None:
        prepared_input_dir = self._preprocessor.prepare_score(sheet_music)

        with tempfile.TemporaryDirectory(prefix="clamp3_score_") as tmp:
            output_dir = Path(tmp) / "output"

            if self._preprocessor.source == "abc":
                return self._embed_preprocessed_dir(
                    input_dir=prepared_input_dir,
                    output_dir=output_dir,
                )

            return self._embed_via_clamp3_embd(
                input_dir=prepared_input_dir,
                output_dir=output_dir,
            )

    def _embed_preprocessed_dir(self, *, input_dir: Path, output_dir: Path) -> np.ndarray:
        """Extract one CLaMP3 vector from txt/interleaved-abc/mtf/npy files."""
        result = self._extract_preprocessed_dir(input_dir=input_dir, output_dir=output_dir)
        vector = self._load_single_vector(output_dir, result=result)
        if self._normalize:
            vector = self._l2_normalize(vector)
        return vector.astype(np.float32)

    def _extract_preprocessed_dir(self, *, input_dir: Path, output_dir: Path) -> subprocess.CompletedProcess[str]:
        script_path = self._resolve_extract_script_path()
        input_dir = input_dir.resolve()
        output_dir = output_dir.resolve()
        output_dir.mkdir(parents=True, exist_ok=True)

        command = [
            self._python_executable,
            str(script_path),
            str(input_dir),
            str(output_dir),
            "--get_global",
        ]
        return self._run_command(command, cwd=script_path.parent, label="CLaMP3 embedding")

    def _embed_via_clamp3_embd(self, *, input_dir: Path, output_dir: Path) -> np.ndarray:
        script_path = self._resolve_clamp3_embd_script_path()
        output_dir.mkdir(parents=True, exist_ok=True)

        command = [
            self._python_executable,
            str(script_path),
            str(input_dir),
            str(output_dir),
            "--get_global",
        ]
        result = self._run_command(command, cwd=self._clamp3_root, label="CLaMP3 embedding")

        vector = self._load_single_vector(output_dir, result=result)
        if self._normalize:
            vector = self._l2_normalize(vector)
        return vector.astype(np.float32)

    def _run_command(
        self,
        command: list[str],
        *,
        cwd: Path,
        label: str,
    ) -> subprocess.CompletedProcess[str]:
        result = subprocess.run(
            command,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=self._timeout_seconds,
        )

        if result.returncode != 0:
            raise RuntimeError(
                f"{label} failed.\n"
                f"Command: {' '.join(command)}\n"
                f"STDOUT:\n{result.stdout}\n"
                f"STDERR:\n{result.stderr}"
            )

        return result

    def _resolve_clamp3_embd_script_path(self) -> Path:
        return self._first_existing(
            [self._clamp3_root / "clamp3_embd.py"],
            "CLaMP3 embedding script",
        )

    def _resolve_extract_script_path(self) -> Path:
        return self._first_existing(
            [self._clamp3_root / "code" / "extract_clamp3.py"],
            "CLaMP3 internal extraction script",
        )

    @staticmethod
    def _first_existing(candidates: list[Path], label: str) -> Path:
        for candidate in candidates:
            if candidate.exists():
                return candidate

        raise FileNotFoundError(
            f"Could not find {label}. Checked: "
            + ", ".join(str(candidate) for candidate in candidates)
        )

    def _load_single_vector(
        self,
        output_dir: Path,
        *,
        result: subprocess.CompletedProcess[str] | None = None,
    ) -> np.ndarray:
        npy_files = sorted(output_dir.rglob("*.npy"))
        if not npy_files:
            details = ""
            if result is not None:
                details = (
                    f"\nSTDOUT:\n{result.stdout}\n"
                    f"STDERR:\n{result.stderr}"
                )
            raise FileNotFoundError(
                f"CLaMP3 did not produce .npy files in {output_dir}."
                f"{details}"
            )

        vector = np.load(npy_files[0])
        vector = np.asarray(vector, dtype=np.float32).squeeze()

        if vector.ndim != 1:
            raise ValueError(f"Expected a 1D CLaMP3 vector, got shape {vector.shape}")

        if vector.shape[0] != self._vector_size:
            raise ValueError(
                f"Expected CLaMP3 vector size {self._vector_size}, got {vector.shape[0]}"
            )

        return vector

    @staticmethod
    def _l2_normalize(vector: np.ndarray) -> np.ndarray:
        norm = np.linalg.norm(vector)
        if norm == 0:
            return vector
        return vector / norm
