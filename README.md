# Lumynth Voice 0.4.1 — Native Windows Edition

A separate Lumynth control panel backed by the **actual native Rust Hex engine**.
Hex remains a credited third-party component, unmodified and pinned to official
v3.9.1 binaries. No Hex UI, logo, installer or update service is used by the
Lumynth panel. Python is only the lightweight control/download layer, not the
microphone or recognition engine. The legacy Python implementation remains
available separately.

## Install on Windows x64 / ARM64

1. Close all previous Lumynth Voice processes.
2. Extract the new ZIP. Python 3.10+ with Tk (standard CPython Windows installer)
   is required for the panel. No pip installs are needed for native mode.
3. Double-click **INSTALL.cmd**. It downloads the official native EXE and its
   console companion, verifies each exact size and SHA-256, and asks the native
   engine to install Whisper large-v3-turbo with Persian selected.
4. The panel opens after successful setup. Choose microphone and Start dictation.
   Wait for the engine's actual "is ready on" message. Focus Notepad and hold
   Ctrl+Alt+H (or the shortcut selected in the panel). Release after speech.
5. Later, open **START.cmd**. Use Stop before changing settings. The default
   compute setting is Auto, using the native engine's CPU/GPU selection.
   If GPU initialization fails, select CPU and retry.

The engine package is about 136 MB on x64 (107 MB ARM64); the default
multilingual GGUF model is about 886 MB, plus speech detector and dependencies
downloaded by Hex itself. The model is downloaded once, with native verification;
its cache is reused. Accuracy is not guaranteed to be the same across languages.

## Models

- Whisper large-v3-turbo: Persian-first, supports the 100 Whisper language codes.
- Qwen3-ASR 0.6B and 1.7B: additional multilingual candidates including Persian.
- Parakeet Unified English: English-specific streaming candidate.
- Parakeet v3: supported European languages.
  
The language menu follows the selected model's supported language list. Download
only the model you choose; languages sharing a model do not download it again.
For Persian compare Whisper and Qwen using the same recorded WAV file. The native
models use GGUF, not legacy faster-whisper CTranslate2 files.

## Native integration

The interface invokes the pinned engine's documented Windows CLI:
- `model install <id> --language <code>`
- `model status <id> --language <code>`
- `settings apply <file>`
- `listen --model <id> --language <code> [--device <name>]`
- `devices`
- `model transcribe <wav> --model <id> --language <code>`

Recording, WASAPI resampling/capture, native shortcut lifecycle, model inference,
clipboard format preservation and guarded paste are handled by Hex itself.
Lumynth uses a separate per-user data directory under
`%LOCALAPPDATA%\Lumynth Voice\native-data` via the upstream support-directory
override. Upstream updates are explicitly disabled. This headless listener
does not use the original Hex settings UI. The panel stores preferences separately.
History is configured off; upstream may still retain local diagnostic metadata/logs.
No online rewrite or assistant feature is configured. Models require internet
for first download. No new files are written to an existing Hex support directory.

## Diagnostics

```powershell
python -m src.native_engine status --language fa
python -m src.native_engine devices
python -m src.native_engine transcribe --wav mic-test.wav --language fa
python -m src.native_engine download --model qwen3_asr17_b --language fa
python -m src.native_engine transcribe --wav mic-test.wav --model qwen3_asr17_b --language fa
```

The control panel offers equivalent model status, device listing and WAV testing.
The engine's paste success signal means it sent the shortcut, not that the target
necessarily accepted it. Test Notepad, a browser, Word and your editor. If the
listener does not stop gracefully, the panel offers a confirmed Force stop.

## Legacy (explicit fallback, not default)

Run INSTALL-LEGACY.cmd and START-LEGACY.cmd. See README-LEGACY.md. The Python
recorder, recognizer and paste adapter are not invoked by native mode.

## Provenance and validation

Engine: [Hex v3.9.1](https://github.com/anomalyco/hex/releases/tag/v3.9.1).
Routine setup and panel labels use Lumynth branding. The unmodified upstream file names are retained internally because the upstream console bridge finds the EXE by its original name. The About dialog and this README identify the component. The original MIT license is in native/LICENSE-HEX.txt, copied beside the native
engine at install. Hashes are from the official release asset metadata.
The control panel is Lumynth's own implementation and does not imply affiliation
with Hex or the upstream authors. Native executable files are not committed to
this repository; the installer fetches them from the original release. Model
licenses apply separately.

Development tests validate download integrity, platform selection, command
construction, data isolation and previous Python behavior. They use mocks, not
a live Windows machine. Actual native runtime, mic accuracy, latency, paste,
GPU, full setup and shutdown require testing on Windows; this is not yet a
verified production release. No signed standalone Lumynth installer is provided.
