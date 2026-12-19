# Lumynth Voice 0.3 — Windows-first local dictation

An independent, offline-first multilingual dictation utility with Persian selected by default.
After the model's initial download, audio is processed locally. No account, API,
network transcription or automatic history storage. Windows is the primary target;
macOS/Linux clipboard mode is experimental and global hotkeys need OS permissions.

## Install or update (PowerShell, Python 3.10–3.12 recommended)

For a downloaded ZIP, extract the **new** archive into a new folder. On Windows, double-click **INSTALL.cmd** to create an isolated environment, install dependencies, and download the Persian-ready multilingual large-v3 model before opening the panel. Next time use **START.cmd**. The first download is several GB; subsequent runs reuse the Hugging Face cache. For a Git clone:
```powershell
git pull --ff-only
python -m pip install -r requirements.txt
python src/main.py --language fa --download-model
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

The language selector includes 100 Whisper language codes (Cantonese requires large-v3 or large-v3-turbo). One download covers the supported languages; there is no separate Persian/English pack. The Download model button downloads the selected model profile if necessary. Use --list-languages to list codes and --offline to require an existing cached model. Accuracy varies by language and model.

Optional native control panel: `python -m src.ui` (Python with Tk installed).
The UI controls a separate engine process. Start/stop and diagnostics are
available; it is not a tray overlay or a Windows installer.

## Diagnose without guessing

1. Close other running copies. Open Notepad (normal, non-elevated).
2. Run `python src/main.py --test-paste` and focus an empty Notepad field within
   five seconds. Expected: **سلام، الان در حال تست هستیم. Lumynth Voice 123**
   This test bypasses the recognizer and microphone. The default uses one clipboard paste, not individual Unicode keystrokes. For a self-checking test in a dedicated local text field, run `python -m src.check_paste` and click Run exact test.
3. Run `python src/main.py --list-mics` and identify the actual input device.
4. Run `python src/main.py --mic 1 --record-test mic-test.wav` (replace 1 with
   the real index). Speak for five seconds. Listen to WAV in a player. A quiet,
   distorted, clipped or wrong recording needs input correction. WAV is saved
   locally only by this explicit command; delete when no longer needed.
5. Run `python src/main.py --language fa --transcribe mic-test.wav`.
   Compare to the exact spoken words. For an accuracy comparison, repeat with
   `--model large-v3-turbo` or `--model medium` (additional download if not cached).
6. Run `python src/main.py --mic 1 --language fa --show-text`, focus Notepad,
   hold Ctrl+Alt+H, speak, release and wait. Repeat in a browser/ChatGPT/Word/
   editor. This checks real focus, input and hotkey integration.
7. If the text is incorrectly recognized, the default is now `large-v3` for accuracy potential; compare
   with `--model large-v3-turbo` or `--model medium` for CPU speed. Avoid auto language for short Persian
   phrases. No fixed model can promise perfect accuracy.

## Output and privacy

Windows default uses a single clipboard paste (native virtual-key Ctrl+V),
not a batch of Unicode keystrokes. This avoids the repeated-final-character
failure reported in 0.2. The clipboard is restored after 1.5 seconds if
unchanged and plain text. If it contains images/rich formatting, copy plain
text first or explicitly opt in to replacing it with `--replace-clipboard`.
The experimental `--paste-method unicode` is available but not recommended.
Some apps, elevated windows and protected fields can reject synthetic input.
Do not run elevated just to bypass protection. On macOS/Linux clipboard
restoration remains text-only and best-effort. Focus changes on Windows prevent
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

0.3 is a reliability foundation, not feature parity with Hex.
Before adding streaming, tray UI, local opt-in history, per-app presets,
meeting transcription or CLI integrations, validate at least 30 real Persian
utterances across short/long speech, mixed English terms and different
microphones; record exact reference, actual output and timing. Measure word
error rate and median/p95 release-to-output latency; test focus and output in
at least four real Windows apps. An interactive exact-match test is provided. No real microphone inference or Windows input test was performed in the Linux development environment.

License: MIT. Independent implementation from Lumynth.motion.
