from dataclasses import dataclass

@dataclass(frozen=True)
class ABCMeasure:
    """ Information extracted from an ABC measure """
    text: str
    number: int

    active_meter: str | None = None
    active_key: str | None = None

    starts_meter_change: bool = False
    starts_key_change: bool = False

    tempo_annotations: tuple[str, ...] = ()
    starts_tempo_change: bool = False
