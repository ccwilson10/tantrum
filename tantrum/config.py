from dataclasses import dataclass, field, replace
from pathlib import Path
import tomllib
from typing import Literal

Mode = Literal["marked", "plain", "debug"]
Backend = Literal["moonshine", "whisper"]
CONFIG_PATH = Path.home() / ".config/tantrum/config.toml"


@dataclass(frozen=True)
class Config:
    hotkey: str = "right_option"
    model: str = "base.en"
    mode: Mode = "marked"
    summary: bool = False
    tags: bool = False
    max_marked_fraction: float = 0.25
    thresholds: tuple[float, float, float] = (1.0, 1.75, 2.5)
    weights: dict[str, float] = field(
        default_factory=lambda: {"loudness": 0.5, "pitch": 0.3, "rate": 0.2}
    )
    polarity_threshold: float = 0.4
    pause_ms: float = 700
    asr: Backend = "moonshine"

    def __post_init__(self) -> None:
        if self.mode not in ("marked", "plain", "debug"):
            raise ValueError("mode must be marked, plain, or debug")
        if self.asr not in ("moonshine", "whisper"):
            raise ValueError("asr must be moonshine or whisper")
        if not 0 <= self.max_marked_fraction <= 1:
            raise ValueError("max_marked_fraction must be between 0 and 1")
        if not (len(self.thresholds) == 3 and 0 < self.thresholds[0] < self.thresholds[1] < self.thresholds[2]):
            raise ValueError("thresholds must contain three increasing positive values")
        if self.weights.keys() != {"loudness", "pitch", "rate"} or any(
            not 0 <= value <= 1 for value in self.weights.values()
        ):
            raise ValueError("weights must define loudness, pitch and rate between 0 and 1")
        if not 0 <= self.polarity_threshold <= 1 or not self.pause_ms > 0:
            raise ValueError("invalid polarity_threshold or pause_ms")

    @classmethod
    def load(cls, path: Path = CONFIG_PATH) -> "Config":
        if not path.exists():
            return cls()
        with path.open("rb") as file:
            data = tomllib.load(file)
        if "thresholds" in data:
            data["thresholds"] = tuple(data["thresholds"])
        if "weights" in data:
            data["weights"] = cls().weights | data["weights"]
        return replace(cls(), **data)
