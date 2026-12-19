# 🎙️ Lumynth Voice

**Fast, offline, privacy-first voice dictation for Persian & English.**  
Hold a hotkey, speak, release — your text is automatically cleaned (Persian letters, half-spaces, punctuation) and pasted right at your cursor.

Built by **[Lumynth.motion](https://instagram.com/lumynth.motion)** | [GitHub](https://github.com/lumynthmusic/lumynth-voice)

---

## ✨ Features
- **100% Offline & Private:** Powered by `faster-whisper` (runs locally on CPU or NVIDIA GPU).
- **Native Persian Polishing:** Automatic Arabic-to-Persian character fixing (`ي`/`ك` → `ی`/`ک`), smart half-space (`نیم‌فاصله`) injection, and punctuation spacing.
- **Clipboard-Safe Paste:** Saves your previous clipboard content, pastes the transcription via `Ctrl+V` (or `Cmd+V` on macOS), and restores your clipboard automatically.
- **Custom Dictionary:** Easily map technical terms or brand names (e.g., `لومینت` → `Lumynth`, `کپ کات` → `CapCut`).
- **Safety Timer:** Automatically stops recording after 60 seconds to prevent stuck hotkeys.
- **Cross-Platform:** Designed for Windows, macOS, and Linux.

---

## 🚀 Quick Start

```bash
git clone https://github.com/lumynthmusic/lumynth-voice.git
cd lumynth-voice
pip install -r requirements.txt
python src/main.py
```

1. Hold **`Ctrl + Alt + H`**
2. Speak in Persian (or change `language` in `src/config.py`)
3. Release — wait a moment for the text to appear at your cursor.
4. Press **`Esc`** to exit.

---

## 🛠️ Tech Stack
- [faster-whisper](https://github.com/SYSTRAN/faster-whisper) (MIT License)
- `sounddevice` & `numpy` for 16kHz audio capture
- `pynput` & `pyperclip` for global hotkeys and clipboard-safe pasting

---

## 📄 License
MIT License — Copyright (c) 2026 **Lumynth.motion**
