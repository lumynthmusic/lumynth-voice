import numpy as np
from faster_whisper import WhisperModel


class SpeechTranscriber:
    def __init__(self, model_size: str, device: str, compute_type: str):
        print(f"[Lumynth Voice] در حال بارگذاری مدل {model_size} روی {device} ({compute_type})...")
        self.model = WhisperModel(model_size, device=device, compute_type=compute_type)
        print("[Lumynth Voice] مدل آماده است.")

    def transcribe(self, audio: np.ndarray, language: str | None = "fa") -> str:
        if audio.size == 0:
            return ""
        segments, _ = self.model.transcribe(
            audio,
            language=language,
            vad_filter=True,
            beam_size=5,
            condition_on_previous_text=False,
        )
        parts = [seg.text.strip() for seg in segments if seg.text.strip()]
        return " ".join(parts).strip()
