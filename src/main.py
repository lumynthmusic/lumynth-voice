import threading
import numpy as np
from pynput import keyboard
from pynput.keyboard import Key

try:
    from .config import Config
    from .recorder import AudioRecorder
    from .transcriber import SpeechTranscriber
    from .text_cleaner import clean_persian_text
    from .typer import paste_text
except ImportError:
    from config import Config
    from recorder import AudioRecorder
    from transcriber import SpeechTranscriber
    from text_cleaner import clean_persian_text
    from typer import paste_text

cfg = Config()
recorder = AudioRecorder(sample_rate=cfg.sample_rate)
transcriber = SpeechTranscriber(
    model_size=cfg.model_size,
    device=cfg.device,
    compute_type=cfg.compute_type,
)

ctrl_pressed = False
alt_pressed = False
hotkey_active = False
lock = threading.Lock()
safety_timer: threading.Timer | None = None


def _cancel_timer() -> None:
    global safety_timer
    if safety_timer is not None:
        safety_timer.cancel()
        safety_timer = None


def _force_stop() -> None:
    global hotkey_active
    with lock:
        if hotkey_active:
            hotkey_active = False
            audio = recorder.stop()
            print("[Lumynth Voice] ⏳ حداکثر زمان ضبط رسید، در حال پردازش...")
            threading.Thread(target=process_audio, args=(audio,), daemon=True).start()


def process_audio(audio: np.ndarray) -> None:
    try:
        if audio.size < int(cfg.sample_rate * cfg.min_duration_sec):
            return
        raw_text = transcriber.transcribe(audio, language=cfg.language)
        if not raw_text:
            print("[Lumynth Voice] صدایی تشخیص داده نشد.")
            return
        if cfg.normalize_persian:
            final_text = clean_persian_text(
                raw_text,
                enable_half_space=cfg.enable_half_space,
                custom_dictionary=cfg.custom_dictionary,
            )
        else:
            final_text = raw_text
        print(f"[Lumynth Voice] متن: {final_text}")
        paste_text(
            final_text,
            delay_sec=cfg.paste_delay_sec,
            restore_clipboard=cfg.restore_clipboard,
        )
    except Exception as exc:
        print(f"[Lumynth Voice] خطا در پردازش: {exc}")


def _is_hotkey_char(key) -> bool:
    # استفاده از Virtual Key Code (مثلاً 0x48 برای H) تا روی کیبورد فارسی/انگلیسی و همراه با Ctrl/Alt کار کند
    if getattr(key, "vk", None) == ord(cfg.hotkey_char.upper()):
        return True
    ch = getattr(key, "char", None)
    return bool(ch and ch.lower() == cfg.hotkey_char.lower())


def on_press(key) -> None:
    global ctrl_pressed, alt_pressed, hotkey_active, safety_timer
    if key in (Key.ctrl_l, Key.ctrl_r, Key.ctrl):
        ctrl_pressed = True
    elif key in (Key.alt_l, Key.alt_r, Key.alt, Key.alt_gr):
        alt_pressed = True
    elif _is_hotkey_char(key) and ctrl_pressed and alt_pressed:
        with lock:
            if not hotkey_active:
                hotkey_active = True
                print("[Lumynth Voice] 🎙️ در حال ضبط... (کلید را رها کنید)")
                recorder.start()
                _cancel_timer()
                safety_timer = threading.Timer(cfg.max_duration_sec, _force_stop)
                safety_timer.daemon = True
                safety_timer.start()


def on_release(key) -> bool | None:
    global ctrl_pressed, alt_pressed, hotkey_active
    if key in (Key.ctrl_l, Key.ctrl_r, Key.ctrl):
        ctrl_pressed = False
    elif key in (Key.alt_l, Key.alt_r, Key.alt, Key.alt_gr):
        alt_pressed = False

    with lock:
        if hotkey_active and (
            _is_hotkey_char(key) or not ctrl_pressed or not alt_pressed
        ):
            hotkey_active = False
            _cancel_timer()
            audio = recorder.stop()
            print("[Lumynth Voice] ⏳ در حال تبدیل به متن...")
            threading.Thread(target=process_audio, args=(audio,), daemon=True).start()

    if key == Key.esc:
        _cancel_timer()
        recorder.stop()
        print("[Lumynth Voice] خروج...")
        return False
    return None


def main() -> None:
    print(
        f"[Lumynth Voice] آماده است. برای دیکتیشن Ctrl+Alt+{cfg.hotkey_char.upper()} را نگه دارید. "
        "برای خروج Esc بزنید."
    )
    with keyboard.Listener(on_press=on_press, on_release=on_release) as listener:
        listener.join()


if __name__ == "__main__":
    main()
