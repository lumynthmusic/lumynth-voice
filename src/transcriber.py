"""Single local speech model; never translate or silently change language."""
import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Transcript:
    text: str
    language: str | None
    confidence: float | None
    warning: str = ""


def looks_wrong_script(text, language):
    if language != "fa":
        return False
    letters = [c for c in text if c.isalpha()]
    persian = sum("\u0600" <= c <= "\u06ff" for c in letters)
    # Accept mixed Persian and technical English; flag full Latin sentences.
    return len(letters) >= 8 and persian == 0 and len(text.split()) >= 3


class SpeechTranscriber:
    def __init__(self, model_size, device, compute_type, model=None, cpu_threads=0):
        if model is None:
            from faster_whisper import WhisperModel
            print(f"[Lumynth Voice] Loading {model_size} / {device} ({compute_type})...")
            model = WhisperModel(model_size, device=device, compute_type=compute_type,
                                 cpu_threads=cpu_threads, num_workers=1)
        self.model = model

    def transcribe(self, audio, language="fa", prompt=None, beam_size=5):
        if not audio.size:
            return Transcript("", language, None)
        segments, info = self.model.transcribe(
            audio, language=language, task="transcribe", vad_filter=True,
            vad_parameters={"min_silence_duration_ms": 450, "speech_pad_ms": 350,
                            "min_speech_duration_ms": 180},
            beam_size=beam_size, temperature=(0.0, 0.2, 0.4),
            condition_on_previous_text=False, initial_prompt=prompt or None,
            log_prob_threshold=-1.0, no_speech_threshold=0.6,
            compression_ratio_threshold=2.4,
        )
        parts = []
        scores = []
        for s in segments:
            txt = s.text.strip()
            if not txt:
                continue
            score = getattr(s, "avg_logprob", None)
            no_speech = getattr(s, "no_speech_prob", 0)
            if score is not None and score < -1.2 and no_speech > 0.5:
                continue
            parts.append(txt)
            if score is not None:
                scores.append(score)
        text = " ".join(parts).strip()
        confidence = sum(scores) / len(scores) if scores else None
        warning = ""
        if looks_wrong_script(text, language):
            warning = "Unexpected Latin-only phrase for Persian; use English mode for English."
        elif confidence is not None and confidence < -1.2:
            warning = "Low model confidence; review the transcript before pasting."
        return Transcript(text, getattr(info, "language", language), confidence, warning)
