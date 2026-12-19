"""Lumynth Voice: local-first dictation for Windows, with a CLI and microphone diagnostics."""
import argparse
import sys
import queue
import threading
import time
from pathlib import Path

import numpy as np

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config import Config
from src.languages import LANGUAGES, validate_language
from src.model_manager import prepare_model
from src.recorder import AudioRecorder
from src.session import Session
from src.text_cleaner import clean_persian_text
from src.transcriber import SpeechTranscriber
from src.typer import focused_target, paste_text


def log(msg):
    print(f"[Lumynth Voice] {msg}", flush=True)


def parser():
    cfg = Config()
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--language", choices=["auto", *LANGUAGES], default=cfg.language)
    p.add_argument("--model", default=cfg.model_size)
    p.add_argument("--device", choices=["cpu", "cuda"], default=cfg.device)
    p.add_argument("--compute-type", default=None)
    p.add_argument("--cpu-threads", type=int, default=0)
    p.add_argument("--mic", help="Microphone index or device name")
    p.add_argument("--channel", type=int, default=1)
    p.add_argument("--paste-method", choices=["auto", "unicode", "clipboard"], default="auto")
    p.add_argument("--prompt", help="Optional spelling/context hint; not a correction model")
    p.add_argument("--beam-size", type=int, default=5, choices=range(1, 11))
    p.add_argument("--no-clean", action="store_true")
    p.add_argument("--show-text", action="store_true", help="Print every result (not saved by app)")
    p.add_argument("--allow-low-confidence", action="store_true")
    p.add_argument("--list-mics", action="store_true")
    p.add_argument("--record-test", type=Path, metavar="WAV", help="Record five seconds locally")
    p.add_argument("--transcribe", type=Path, metavar="AUDIO", help="Transcribe a file, no paste")
    p.add_argument("--download-model", action="store_true", help="Download selected multilingual model and exit")
    p.add_argument("--offline", action="store_true", help="Use cached model only")
    p.add_argument("--replace-clipboard", action="store_true", help="Explicitly allow replacing clipboard content")
    p.add_argument("--list-languages", action="store_true")
    p.add_argument("--test-paste", action="store_true", help="Five seconds to focus a blank field")
    return p


def model_for(args):
    model_path = prepare_model(args.model, args.language, offline=args.offline)
    return SpeechTranscriber(model_path, args.device,
                             args.compute_type or ("float16" if args.device == "cuda" else "int8"),
                             cpu_threads=args.cpu_threads)


def lang(args):
    return None if args.language == "auto" else args.language


def key_name(key):
    name = getattr(key, "name", None)
    if name:
        return name
    vk = getattr(key, "vk", None)
    if vk is not None and (0x41 <= vk <= 0x5A or 0x30 <= vk <= 0x39):
        return chr(vk).lower()
    ch = getattr(key, "char", None)
    return ch.lower() if ch else str(vk)


def physical_keys_clear():
    import platform
    if platform.system() != "Windows":
        return True
    import ctypes
    user = ctypes.WinDLL("user32")
    return not any(user.GetAsyncKeyState(vk) & 0x8000 for vk in
                   (0x10, 0x11, 0x12, 0x48, 0x5B, 0x5C))


class Dictation:
    def __init__(self, args, recorder, model):
        self.args = args
        self.cfg = Config()
        self.recorder = recorder
        self.model = model
        self.session = Session(self.cfg.hotkey_char)
        self.events = queue.Queue()
        self.stop_event = threading.Event()
        self.keys_released = threading.Event()
        self.keys_released.set()
        self.target = None
        self.last_text = ""
        self.worker = None
        self.deadline = None
        self.language = lang(args)

    def on_press(self, key):
        self.events.put(("press", key_name(key)))

    def on_release(self, key):
        self.events.put(("release", key_name(key)))

    def _start(self):
        self.last_text = ""
        self.target = focused_target()
        self.recorder.start()
        self.deadline = time.monotonic() + self.cfg.max_duration_sec
        log(f"🎙 Recording ({self.language or 'auto'}). Release shortcut to finish.")

    def _stop(self):
        self.deadline = None
        audio = self.recorder.stop()
        rms, peak = self.recorder.last_levels
        log(f"Audio: {audio.size / 16000:.2f}s | RMS {rms:.4f} | peak {peak:.4f} "
            f"| callback warnings {self.recorder.overflows}")
        if audio.size < int(16000 * self.cfg.min_duration_sec) or rms < 0.0008:
            log("Too short or too quiet. Check microphone with --list-mics / --record-test.")
            self.session.complete()
            return
        log("⏳ Transcribing...")
        self.worker = threading.Thread(target=self._process,
                                       args=(audio, self.target, self.language), daemon=True)
        self.worker.start()

    def _process(self, audio, target, language):
        try:
            started = time.monotonic()
            result = self.model.transcribe(audio, language, self.args.prompt, self.args.beam_size)
            if not result.text:
                log("No speech recognized.")
                return
            text = result.text
            if not self.args.no_clean and (language == "fa" or result.language == "fa"):
                text = clean_persian_text(text, self.cfg.enable_half_space,
                                          self.cfg.custom_dictionary)
            self.last_text = text
            log(f"Recognized ({result.language}, {time.monotonic()-started:.2f}s, avg logprob {result.confidence})")
            if self.args.show_text:
                log(f"Text: {text}")
            if result.warning and not self.args.allow_low_confidence:
                log(f"Not pasted: {result.warning} | Ctrl+Alt+J: copy last result.")
                log(f"Review: {text}")
                return
            until = time.monotonic() + 6
            while not self.stop_event.is_set() and time.monotonic() < until:
                if self.keys_released.wait(0.05) and physical_keys_clear():
                    time.sleep(0.08)
                    if self.keys_released.is_set() and physical_keys_clear():
                        break
            else:
                log("Shortcut still held or exiting; result retained in memory.")
                return
            if self.stop_event.is_set():
                return
            paste_text(text, self.cfg.paste_delay_sec, self.cfg.restore_clipboard and not self.args.replace_clipboard,
                       self.args.paste_method, target)
            log("Text sent to original field (app acceptance not independently verified).")
        except Exception as exc:
            log(f"Dictation error: {exc}. Ctrl+Alt+J copies last recognized result, if available.")
        finally:
            self.events.put(("done", None))

    def _command(self, name):
        ctrl = bool(self.session.down & {"ctrl", "ctrl_l", "ctrl_r"})
        alt = bool(self.session.down & {"alt", "alt_l", "alt_r"})
        if not (ctrl and alt):
            return
        if name == "q":
            self.stop_event.set()
        elif self.session.state == "idle" and name in ("1", "2", "3", "4"):
            selected = {"1": "fa", "2": "en", "3": "tr", "4": None}[name]
            validate_language(self.args.model, selected)
            self.language = selected
            log(f"Language: {self.language or 'auto'}")
        elif self.session.state == "idle" and name == "j":
            if self.last_text:
                try:
                    import pyperclip
                    pyperclip.copy(self.last_text)
                    log("Last recognized text copied (clipboard replaced on request).")
                except Exception as exc:
                    log(f"Copy failed: {exc}")

    def run(self):
        from pynput import keyboard
        log("Ready: hold Ctrl+Alt+H | Ctrl+Alt+1 Persian / 2 English / 3 Turkish / 4 Auto")
        log("Ctrl+Alt+J copy last text | Ctrl+Alt+Q quit. Focus a text field first.")
        with keyboard.Listener(on_press=self.on_press, on_release=self.on_release) as listener:
            try:
                while not self.stop_event.is_set() and listener.is_alive():
                    try:
                        kind, name = self.events.get(timeout=0.05)
                    except queue.Empty:
                        kind, name = None, None
                    try:
                        action = None
                        if kind == "press":
                            fresh = name not in self.session.down
                            action = self.session.press(name)
                            if fresh:
                                self._command(name)
                        elif kind == "release":
                            action = self.session.release(name)
                        elif kind == "done":
                            self.session.complete()
                        if self.session.keys_clear:
                            self.keys_released.set()
                        else:
                            self.keys_released.clear()
                        if self.deadline and time.monotonic() >= self.deadline:
                            action = self.session.timeout() or action
                        if action == "start":
                            self._start()
                        elif action == "stop":
                            self._stop()
                    except Exception as exc:
                        log(f"Recording error: {exc}")
                        self.deadline = None
                        self.session.complete()
            finally:
                self.stop_event.set()
                if self.recorder.is_recording:
                    self.recorder.stop()
                listener.stop()
                if self.worker and self.worker.is_alive():
                    self.worker.join(timeout=2)


def main(argv=None):
    args = parser().parse_args(argv)
    if args.list_languages:
        for code, name in LANGUAGES.items():
            print(f"{code}: {name}")
        return
    if args.download_model:
        prepare_model(args.model, args.language, offline=args.offline)
        return
    if args.test_paste:
        log("Focus an empty Notepad text field in 5 seconds...")
        time.sleep(5)
        paste_text("سلام، الان در حال تست هستیم. Lumynth Voice 123",
                   method=args.paste_method, restore_clipboard=not args.replace_clipboard, target=focused_target())
        log("Test sent; inspect the destination.")
        return
    if args.list_mics:
        import sounddevice as sd
        print(sd.query_devices())
        print("Default input/output:", sd.default.device)
        return
    if args.transcribe:
        from faster_whisper.audio import decode_audio
        audio = decode_audio(str(args.transcribe), sampling_rate=16000)
        result = model_for(args).transcribe(audio, lang(args), args.prompt, args.beam_size)
        print(result.text)
        if result.warning:
            log(result.warning)
        return
    mic = int(args.mic) if args.mic and args.mic.isdigit() else args.mic
    recorder = AudioRecorder(device=mic, channel=args.channel)
    if args.record_test:
        import wave
        log("Recording five seconds. Speak now.")
        recorder.start()
        try:
            time.sleep(5)
        finally:
            audio = recorder.stop()
        with wave.open(str(args.record_test), "wb") as f:
            f.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
            f.writeframes((np.clip(audio, -1, 1) * 32767).astype("<i2").tobytes())
        log(f"Saved {args.record_test} | RMS/peak {recorder.last_levels}. Audio is local.")
        return
    validate_language(args.model, args.language)
    Dictation(args, recorder, model_for(args)).run()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        log("Stopped.")
    except Exception as exc:
        log(f"Startup/runtime error: {exc}")
        raise SystemExit(1)
