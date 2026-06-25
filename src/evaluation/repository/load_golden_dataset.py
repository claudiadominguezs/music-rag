import json
from pathlib import Path

from src.evaluation.domain.sample import Sample


def load_golden_dataset(path: str | Path) -> list[Sample]:
    dataset_path = Path(path)
    raw_data = json.loads(dataset_path.read_text(encoding="utf-8"))
    return [Sample.from_dict(item) for item in raw_data]
