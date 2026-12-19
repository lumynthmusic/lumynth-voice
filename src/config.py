from dataclasses import dataclass, field


@dataclass
class Config:
    # Model settings: "large-v3-turbo" | "medium" | "small"
    model_size: str = "large-v3-turbo"
    device: str = "cpu"            # Use "cuda" for NVIDIA GPUs
    compute_type: str = "int8"     # Use "float16" on CUDA, "int8" on CPU
    language: str | None = "fa"    # "fa" for Persian, "en" for English, None for auto-detect

    # Audio settings
    sample_rate: int = 16000
    min_duration_sec: float = 0.4
    max_duration_sec: float = 60.0  # Safety limit against stuck hotkeys

    # Hotkey & Paste settings
    hotkey_char: str = "h"          # Ctrl + Alt + H (hold to record)
    paste_delay_sec: float = 0.08
    restore_clipboard: bool = True

    # Persian text normalization
    normalize_persian: bool = True
    enable_half_space: bool = True
    custom_dictionary: dict[str, str] = field(default_factory=lambda: {
        "لومینت": "Lumynth",
        "گیت هاب": "GitHub",
        "ویسپر": "Whisper",
        "کپ کات": "CapCut",
    })
