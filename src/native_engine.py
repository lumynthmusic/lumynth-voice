"""Lumynth adapter for the unmodified, pinned MIT-licensed Hex Windows engine.

The Python layer only downloads/verifies and launches native commands.
Microphone, ASR, hotkeys, clipboard and insertion belong to the Rust engine.
"""
import argparse
import hashlib
import json
import os
import platform
import signal
import subprocess
import tempfile
import urllib.request
from pathlib import Path

from src.languages import LANGUAGES

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = json.loads((ROOT / "native" / "engine.json").read_text(encoding="utf-8"))
DEFAULT_MODEL = "whisper_large_v3_turbo"
DISPLAY_NAMES = {"hex.exe": "Lumynth Voice — native engine",
                 "hex.com": "Lumynth Voice — command bridge"}


def display_engine_message(line):
    """Brand known operational messages only; never rewrite recognized speech."""
    if line.startswith("Hex is ready on "):
        return line.replace("Hex is ready on ", "Lumynth Voice is ready on ", 1)
    if line.startswith("hex: "):
        return "Voice engine: " + line[len("hex: "):]
    if line.startswith("Hex is already running"):
        return line.replace("Hex is already running", "Voice engine is already running", 1)
    return line
QWEN = frozenset("zh en yue ar de fr es pt id it ko ru th vi ja tr hi ms nl sv da fi pl cs tl fa el ro hu mk".split())
PARAKEET = frozenset("bg hr cs da nl en et fi fr de el hu it lv lt mt pl pt ro ru sk sl es sv uk".split())
MODELS = {
    DEFAULT_MODEL: ("Whisper large-v3-turbo • multilingual", frozenset(LANGUAGES) | {"auto"}),
    "qwen3_asr06_b": ("Qwen3-ASR 0.6B • multilingual alternative", QWEN | {"auto"}),
    "qwen3_asr17_b": ("Qwen3-ASR 1.7B • quality alternative", QWEN | {"auto"}),
    "parakeet_unified_en": ("Parakeet Unified • English", frozenset({"en"})),
    "parakeet_v3": ("Parakeet v3 • European languages", PARAKEET | {"auto"}),
}


def data_root():
    if platform.system() != "Windows":
        raise RuntimeError("This native package currently targets Windows.")
    local = os.environ.get("LOCALAPPDATA")
    if not local:
        raise RuntimeError("LOCALAPPDATA not available.")
    return Path(local) / "Lumynth Voice"


def architecture(machine=None):
    machine = (machine or os.environ.get("PROCESSOR_ARCHITEW6432") or platform.machine()).lower()
    if machine in ("amd64", "x86_64"):
        return "x64"
    if machine in ("arm64", "aarch64"):
        return "arm64"
    raise RuntimeError(f"Unsupported Windows architecture: {machine}")


def file_digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def verified(path, entry):
    return path.is_file() and path.stat().st_size == entry["bytes"] and file_digest(path) == entry["sha256"]


def download_asset(path, entry, progress=print):
    """Download only release URLs from the pinned manifest; never execute incomplete bytes."""
    label = DISPLAY_NAMES.get(path.name, "Native component")
    if verified(path, entry):
        progress(f"Verified cache: {label}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, scratch = tempfile.mkstemp(prefix=path.name + ".", suffix=".partial", dir=path.parent)
    partial = Path(scratch)
    try:
        request = urllib.request.Request(entry["url"], headers={"User-Agent": "Lumynth-Voice/0.4.1"})
        digest = hashlib.sha256()
        total = 0
        last_percent = -1
        with os.fdopen(fd, "wb") as out, urllib.request.urlopen(request, timeout=60) as response:
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                total += len(chunk)
                if total > entry["bytes"]:
                    raise RuntimeError("Engine download exceeds release size.")
                digest.update(chunk)
                out.write(chunk)
                percent = total * 100 // entry["bytes"]
                if percent // 10 != last_percent // 10:
                    progress(f"Downloading {label}: {percent}%")
                    last_percent = percent
        if total != entry["bytes"] or digest.hexdigest() != entry["sha256"]:
            raise RuntimeError("Engine integrity check failed; no executable installed.")
        os.replace(partial, path)
        progress(f"Verified: {label}")
    finally:
        partial.unlink(missing_ok=True)


def engine_language(model, language):
    return "fil" if model.startswith("qwen3_") and language == "tl" else language


def check_selection(model, language):
    if model not in MODELS:
        raise ValueError("Unknown native model")
    if language not in MODELS[model][1]:
        raise ValueError("That model does not support the selected language.")


class NativeEngine:
    def __init__(self, root=None, arch=None):
        self.root = Path(root) if root is not None else data_root()
        self.arch = arch or architecture()
        self.bin = self.root / "engine" / MANIFEST["version"] / self.arch
        self.support = self.root / "native-data"
        self.exe = self.bin / "hex.exe"
        self.console = self.bin / "hex.com"
        self.checked = False

    def environment(self):
        env = dict(os.environ)
        env["HEX_APPLICATION_SUPPORT_DIR"] = str(self.support.resolve())
        env["HEX_DISABLE_UPDATES"] = "1"
        return env

    def install_engine(self, progress=print):
        for name, asset in MANIFEST["assets"][self.arch].items():
            download_asset(self.bin / name, asset, progress)
        (self.bin / "LICENSE-HEX.txt").write_bytes((ROOT / "native" / "LICENSE-HEX.txt").read_bytes())
        self.checked = True
        self.support.mkdir(parents=True, exist_ok=True)

    def verify_engine(self):
        if not self.checked:
            for name, entry in MANIFEST["assets"][self.arch].items():
                if not verified(self.bin / name, entry):
                    raise RuntimeError("Native engine missing or altered. Run INSTALL.cmd.")
            self.checked = True

    def command(self, args, capture=False):
        self.verify_engine()
        if capture:
            # Raw output matters for status parsing, device names and transcripts.
            return subprocess.run([str(self.console), *args], env=self.environment(),
                                  cwd=self.bin, check=True, text=True, encoding="utf-8",
                                  errors="replace", capture_output=True)
        # The command bridge remains unmodified; suppress no diagnostics.
        with subprocess.Popen([str(self.console), *args], env=self.environment(),
                              cwd=self.bin, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                              errors="replace") as proc:
            for line in proc.stdout:
                print(display_engine_message(line), end="", flush=True)
            code = proc.wait()
        if code:
            raise RuntimeError(f"Native voice engine command failed (exit {code}). See the diagnostic above.")
        return subprocess.CompletedProcess(args, code)

    def settings(self, device="auto", hotkey="ctrl+alt+h", microphone=None):
        if device not in ("auto", "cpu", "gpu"):
            raise ValueError("Unknown compute device")
        # All keys are documented by the pinned engine's settings registry.
        values = {"dictation_hotkey": hotkey, "shortcut_mode": "hold",
                  "history_retention": "off", "release_microphone_while_idle": True,
                  "transcription_device": device, "clean_up_what_i_say": False,
                  
                  "paste_with_shift": False}
        self.support.mkdir(parents=True, exist_ok=True)
        fd, settings = tempfile.mkstemp(suffix=".json", dir=self.support)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                json.dump(values, stream)
            self.command(["settings", "apply", settings])
        finally:
            Path(settings).unlink(missing_ok=True)

    def download_model(self, model=DEFAULT_MODEL, language="fa"):
        check_selection(model, language)
        self.command(["model", "install", model, "--language", engine_language(model, language)])

    def model_status(self, model, language):
        check_selection(model, language)
        return self.command(["model", "status", model, "--language", engine_language(model, language)], capture=True).stdout.strip()

    def ensure_ready(self, model, language):
        status = self.model_status(model, language)
        if not any(line.startswith("installed\tverified\t") for line in status.splitlines()):
            raise RuntimeError("Model not verified. Choose Download model before Start.")

    def listener_args(self, model, language, mic=""):
        check_selection(model, language)
        result = ["listen", "--model", model, "--language", engine_language(model, language)]
        if mic.strip():
            result.extend(["--device", mic.strip()])
        return result

    def listen(self, model, language, mic="", device="auto", hotkey="ctrl+alt+h"):
        self.ensure_ready(model, language)
        self.settings(device, hotkey)
        args = self.listener_args(model, language, mic)
        # Launch the actual GUI-subsystem native EXE, not the .com relay:
        # the returned handle owns the listener directly.
        return subprocess.Popen([str(self.exe), *args], env=self.environment(), cwd=self.bin,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                encoding="utf-8", errors="replace", bufsize=1,
                                creationflags=getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0))

    def transcribe(self, path, model, language):
        self.ensure_ready(model, language)
        return self.command(["model", "transcribe", str(Path(path).resolve()), "--model", model,
                             "--language", engine_language(model, language)], capture=True).stdout

    def devices(self):
        return self.command(["devices"], capture=True).stdout


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["setup", "download", "devices", "status", "listen", "transcribe"])
    parser.add_argument("--language", default="fa", choices=["auto", *LANGUAGES])
    parser.add_argument("--model", default=DEFAULT_MODEL, choices=MODELS.keys())
    parser.add_argument("--device", default="auto", choices=["auto","cpu","gpu"])
    parser.add_argument("--mic", default="")
    parser.add_argument("--wav")
    args = parser.parse_args()
    engine = NativeEngine()
    if args.action == "setup":
        engine.install_engine()
        engine.download_model(args.model, args.language)
        engine.settings(args.device)
        print("Lumynth Voice native engine installed. Run START.cmd.")
    elif args.action == "download":
        engine.download_model(args.model, args.language)
    elif args.action == "devices":
        print(engine.devices())
    elif args.action == "status":
        print(engine.model_status(args.model, args.language))
    elif args.action == "transcribe":
        if not args.wav:
            parser.error("--wav is required for transcribe")
        print(engine.transcribe(args.wav, args.model, args.language))
    else:
        proc = engine.listen(args.model, args.language, args.mic, args.device)
        try:
            for line in proc.stdout:
                print(display_engine_message(line), end="", flush=True)
            raise SystemExit(proc.wait())
        except KeyboardInterrupt:
            proc.send_signal(signal.CTRL_BREAK_EVENT)
            proc.wait(timeout=20)


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as error:
        print(f"Lumynth Voice: voice engine command failed (exit {error.returncode}).", flush=True)
        if error.stderr:
            print(error.stderr, flush=True)
        raise SystemExit(1)
    except (RuntimeError, ValueError, OSError) as error:
        print(f"Lumynth Voice: {error}", flush=True)
        raise SystemExit(1)
