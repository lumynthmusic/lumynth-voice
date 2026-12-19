# Lumynth Voice 0.2 — Windows-first local dictation

An independent, offline-first Persian, English and Turkish dictation utility.
After the model's initial download, audio is processed locally. No account, API,
network transcription or automatic history storage. Windows is the primary target;
macOS/Linux clipboard mode is experimental and global hotkeys need OS permissions.

## Install or update (PowerShell, Python 3.10–3.12 recommended)

For a downloaded ZIP, extract the **new** archive into a new folder. For a Git clone:
```powershell
git pull --ff-only
python -m pip install -r requirements.txt
python src/main.py --language fa --show-text
```
The first model download can take time. CPU/int8 is the default; NVIDIA GPU is
optional with compatible CUDA/cuDNN (not installed automatically).
Focus an editable field and hold Ctrl+Alt+H; release all keys and wait for one
result. While processing, a second recording is intentionally not accepted.

| Shortcut | Function |
|---|---|
| Ctrl+Alt+H | Hold to dictate; release to process |
| Ctrl+Alt+1 / 2 / 3 / 4 | Persian / English / Turkish / Auto (when idle) |
| Ctrl+Alt+J | Copy last recognized text on demand, replacing clipboard |
| Ctrl+Alt+Q | Quit (plain Escape is no longer intercepted) |

Optional native control panel: `python -m src.ui` (Python with Tk installed).
The UI controls a separate engine process. Start/stop and diagnostics are
available; it is not a tray overlay or a Windows installer.

## Diagnose without guessing

1. Close other running copies. Open Notepad (normal, non-elevated).
2. Run `python src/main.py --test-paste` and focus an empty Notepad field within
   five seconds. Expected: **سلام، الان در حال تست هستیم. Lumynth Voice 123**
   This test bypasses the recognizer and microphone. If the target does not
   accept Unicode input, repeat with `--paste-method clipboard`.
3. Run `python src/main.py --list-mics` and identify the actual input device.
4. Run `python src/main.py --mic 1 --record-test mic-test.wav` (replace 1 with
   the real index). Speak for five seconds. Listen to WAV in a player. A quiet,
   distorted, clipped or wrong recording needs input correction. WAV is saved
   locally only by this explicit command; delete when no longer needed.
5. Run `python src/main.py --language fa --transcribe mic-test.wav`.
   Compare to the exact spoken words. For an accuracy comparison, repeat with
   `--model large-v3` (additional model download; may be much slower).
6. Run `python src/main.py --mic 1 --language fa --show-text`, focus Notepad,
   hold Ctrl+Alt+H, speak, release and wait. Repeat in a browser/ChatGPT/Word/
   editor. This checks real focus, input and hotkey integration.
7. If the text is incorrectly recognized, use `--model large-v3`, or compare
   with `--model medium` for CPU speed. Avoid auto language for short Persian
   phrases. No fixed model can promise perfect accuracy.

## Output and privacy

Windows default uses Unicode SendInput, not clipboard. Some apps, elevated
windows, and protected fields can reject synthetic input. Do not run elevated
just to bypass protection. Use `--paste-method clipboard` for compatible
apps; it restores prior plain text after a delay if unchanged, and refuses to
replace non-text clipboard formats on Windows. On macOS/Linux clipboard
restoration is text-only and best-effort. Focus changes on Windows prevent
most accidental insertion into another window, but same-app field changes
may not be detectable. Use Ctrl+Alt+J to retrieve the last result if needed.
The app cannot independently verify whether the target accepted the text.
Low-confidence/Latin-only long phrases in Persian mode are held for review;
this heuristic can flag legitimate English phrases. Use English mode for
English; `--allow-low-confidence` bypasses the heuristic explicitly.
No auto-paste is attempted for silence or very short recordings.

## Local quality tools

`python -m unittest discover -s tests -v` — unit tests for hotkey state,
resampling, normalization, transcription arguments and mocked insertion.
Tests do not validate live Windows audio or real inference accuracy.

Configuration dictionary: edit `src/config.py`. Optional contextual spelling
hint: `--prompt "Lumynth, GitHub, After Effects"` (can bias recognition).
`--no-clean` disables Persian normalization. `--show-text` prints results;
rejected text is printed for review, never saved by the engine.

## Roadmap and acceptance gates

0.2 is a reliability foundation, not feature parity with Hex.
Before adding streaming, tray UI, local opt-in history, per-app presets,
meeting transcription or CLI integrations, validate at least 30 real Persian
utterances across short/long speech, mixed English terms and different
microphones; record exact reference, actual output and timing. Measure word
error rate and median/p95 release-to-output latency; test focus and output in
at least four real Windows apps. No microphone/audio benchmark or live
Windows target test was performed in the development environment.

License: MIT. Independent implementation from Lumynth.motion.
