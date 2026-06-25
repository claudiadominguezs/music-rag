import json
import subprocess
from pathlib import Path
from typing import Any


class PagedABCJSRenderer:
    """Render ABC scores into A4 PNG pages, a PDF, and a manifest."""

    def __init__(
        self,
        script_path: Path,
        output_root: Path,
        node_executable: str = "node",
        create_pdf: bool = True,
    ) -> None:
        self.script_path = Path(script_path)
        self.output_root = Path(output_root)
        self.node_executable = node_executable
        self.create_pdf = create_pdf
        self.manifest_dir = self.output_root / "manifests"
        self.pdf_dir = self.output_root / "pdf"

        self.output_root.mkdir(parents=True, exist_ok=True)
        self.manifest_dir.mkdir(parents=True, exist_ok=True)
        self.pdf_dir.mkdir(parents=True, exist_ok=True)

    def render_abc_file(
        self,
        abc_path: Path,
        base_name: str | None = None,
    ) -> dict[str, Any]:
        abc_path = Path(abc_path)
        score_name = base_name or abc_path.stem
        manifest_path = self.manifest_dir / f"{score_name}.json"

        cmd = [
            self.node_executable,
            str(self.script_path),
            str(abc_path),
            str(self.output_root),
            score_name,
        ]

        result = subprocess.run(cmd, capture_output=True, text=True)

        if result.returncode != 0:
            raise RuntimeError(
                f"Error rendering {abc_path}:\n"
                f"STDOUT:\n{result.stdout}\n\n"
                f"STDERR:\n{result.stderr}"
            )

        if not manifest_path.exists():
            raise FileNotFoundError(f"Manifest was not generated: {manifest_path}")

        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        page_png_paths = [
            Path(page_path) for page_path in manifest.get("page_png_paths", [])
        ]

        pdf_path = Path(manifest["pdf_path"]) if manifest.get("pdf_path") else None
        if pdf_path is None and self.create_pdf:
            pdf_path = self.pdf_dir / f"{score_name}.pdf"
            self._build_pdf_from_pages(page_png_paths, pdf_path)
            manifest["pdf_path"] = str(pdf_path)
            manifest_path.write_text(
                json.dumps(manifest, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )

        return {
            "pdf_path": pdf_path,
            "page_png_paths": page_png_paths,
            "page_count": int(manifest.get("page_count", 0)),
            "manifest_path": manifest_path,
            "manifest": manifest,
        }

    @staticmethod
    def _build_pdf_from_pages(page_png_paths: list[Path], pdf_path: Path) -> None:
        if not page_png_paths:
            raise ValueError("No PNG pages were generated, so PDF cannot be built")

        try:
            from PIL import Image
        except ImportError as exc:
            raise RuntimeError(
                "Pillow is required to export paged scores to PDF. "
                "Install it with: pip install pillow"
            ) from exc

        images = []
        try:
            for page_path in page_png_paths:
                with Image.open(page_path) as image:
                    images.append(image.convert("RGB"))

            first_page, remaining_pages = images[0], images[1:]
            pdf_path.parent.mkdir(parents=True, exist_ok=True)
            first_page.save(
                pdf_path,
                save_all=True,
                append_images=remaining_pages,
                resolution=150,
            )
        finally:
            for image in images:
                image.close()
