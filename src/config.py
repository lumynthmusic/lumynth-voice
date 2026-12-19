from dataclasses import dataclass, field


@dataclass
class Config:
    model_size: str = "large-v3-turbo"
    device: str = "cpu"
    compute_type: str = "int8"
    language: str | None = "fa"
    sample_rate: int = 16000
    min_duration_sec: float = 0.55
    max_duration_sec: float = 60.0
    hotkey_char: str = "h"
    paste_delay_sec: float = 0.12
    restore_clipboard: bool = True
    normalize_persian: bool = True
    enable_half_space: bool = True
    custom_dictionary: dict[str, str] = field(default_factory=lambda: {
        "لومینت": "Lumynth", "گیت هاب": "GitHub", "ویسپر": "Whisper", "کپ کات": "CapCut",
    })
