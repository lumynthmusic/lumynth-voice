import unittest
from types import SimpleNamespace
from unittest.mock import patch, MagicMock
import numpy as np
from src.session import Session
from src.recorder import prepare_audio, AudioRecorder
from src.transcriber import SpeechTranscriber, Transcript, looks_wrong_script
from src.text_cleaner import clean_persian_text
from src.typer import utf16_units, paste_text
from src.main import Dictation, parser, key_name


def start(s):
    s.press("ctrl_l")
    s.press("alt_l")
    return s.press("h")


class StateTests(unittest.TestCase):
    def test_key_repeat(self):
        s = Session()
        self.assertEqual(start(s), "start")
        self.assertIsNone(s.press("h"))
        self.assertEqual(s.release("h"), "stop")
        self.assertIsNone(s.release("alt_l"))

    def test_modifier_release_and_busy(self):
        s = Session()
        start(s)
        self.assertEqual(s.release("ctrl_l"), "stop")
        self.assertFalse(s.keys_clear)
        s.release("alt_l")
        s.release("h")
        self.assertTrue(s.keys_clear)
        self.assertIsNone(start(s))
        s.complete()
        self.assertIsNone(s.press("h"))
        s.release("h")
        self.assertEqual(s.press("h"), "start")

    def test_timer_no_second_stop(self):
        s = Session()
        start(s)
        self.assertEqual(s.timeout(), "stop")
        self.assertIsNone(s.timeout())
        self.assertIsNone(s.release("h"))

    def test_two_modifiers(self):
        s = Session()
        start(s)
        s.press("ctrl_r")
        self.assertIsNone(s.release("ctrl_l"))
        self.assertEqual(s.release("ctrl_r"), "stop")

    def test_altgr_does_not_trigger(self):
        s = Session()
        s.press("ctrl_l")
        s.press("alt_gr")
        self.assertIsNone(s.press("h"))

    def test_virtual_key(self):
        self.assertEqual(key_name(SimpleNamespace(vk=0x48, char="ا")), "h")
        self.assertEqual(key_name(SimpleNamespace(vk=0x31, char=None)), "1")


class AudioTests(unittest.TestCase):
    def test_native_rate(self):
        signal = 0.05 * np.sin(2*np.pi*440*np.arange(48000)/48000)
        audio, rms, peak = prepare_audio(signal, 48000)
        self.assertEqual(len(audio), 16000)
        self.assertEqual(audio.dtype, np.float32)
        self.assertGreater(rms, 0.01)
        self.assertLessEqual(np.max(np.abs(audio)), 1)

    def test_dc_and_silence_not_amplified(self):
        out, rms, peak = prepare_audio(np.full(48000, 0.2, dtype=np.float32), 48000)
        self.assertLess(rms, 1e-6)
        self.assertLess(np.max(np.abs(out)), 1e-6)

    def test_quiet_gain(self):
        x = np.tile([0.003, -0.003], 8000)
        out, rms, _ = prepare_audio(x, 16000)
        self.assertAlmostEqual(rms, .003, places=5)
        self.assertAlmostEqual(float(np.max(out)), .012, places=5)

    def test_input_failure_resets(self):
        sd = MagicMock()
        sd.query_devices.return_value = {"max_input_channels": 1, "default_samplerate": 48000}
        sd.InputStream.return_value.start.side_effect = RuntimeError("mic")
        r = AudioRecorder()
        with patch.dict("sys.modules", {"sounddevice": sd}):
            with self.assertRaises(RuntimeError):
                r.start()
        self.assertFalse(r.is_recording)
        self.assertIsNone(r._stream)
        sd.InputStream.return_value.close.assert_called_once()


class SpeechTests(unittest.TestCase):
    def test_persian_explicit(self):
        model = MagicMock()
        model.transcribe.return_value = (iter([SimpleNamespace(text="سلام", avg_logprob=-.2)]),
                                         SimpleNamespace(language="fa"))
        out = SpeechTranscriber("x","cpu","int8",model=model).transcribe(np.ones(16000),"fa")
        self.assertEqual(out.text, "سلام")
        kwargs = model.transcribe.call_args.kwargs
        self.assertEqual(kwargs["language"], "fa")
        self.assertEqual(kwargs["task"], "transcribe")
        self.assertFalse(kwargs["condition_on_previous_text"])

    def test_wrong_script(self):
        self.assertTrue(looks_wrong_script("Pallon thar holu testastu", "fa"))
        self.assertFalse(looks_wrong_script("سلام GitHub", "fa"))
        self.assertFalse(looks_wrong_script("this is English", "en"))

    def test_no_speech(self):
        model = MagicMock()
        model.transcribe.return_value = ([SimpleNamespace(text="bad", avg_logprob=-2, no_speech_prob=.9)],
                                        SimpleNamespace(language="fa"))
        self.assertEqual(SpeechTranscriber("x","cpu","int8",model=model).transcribe(np.ones(4)).text, "")

    def test_normalizer(self):
        self.assertEqual(clean_persian_text("من مي خواهم کتاب ها را بخوانم ."), "من می‌خواهم کتاب‌ها را بخوانم.")
        self.assertEqual(clean_persian_text("به هر مؤسسه ای"), "به هر مؤسسه ای")
        self.assertEqual(clean_persian_text("کپ کات و کپ کاتک", custom_dictionary={"کپ کات":"CapCut"}), "CapCut و کپ کاتک")


class OutputTests(unittest.TestCase):
    def test_utf16(self):
        self.assertEqual(utf16_units("ا😀"), [0x627, 0xd83d, 0xde00])

    def test_focus_guard(self):
        with self.assertRaisesRegex(RuntimeError, "Focus changed"):
            paste_text("سلام", target=(1,2), target_getter=lambda:(1,3))

    @patch("src.typer.windows_unicode")
    @patch("src.typer._windows", return_value=True)
    def test_direct_unicode(self, windows, send):
        paste_text("سلام 😀", method="unicode", target=(1,2), target_getter=lambda:(1,2))
        send.assert_called_once_with("سلام 😀")

    @patch("src.typer.time.sleep")
    @patch("src.typer.windows_paste")
    @patch("src.typer.windows_unicode")
    @patch("src.typer.clipboard_sequence", return_value=7)
    @patch("src.typer.windows_has_nontext_clipboard", return_value=False)
    @patch("src.typer._windows", return_value=True)
    def test_default_pastes_whole_payload(self, win, nontext, seq, unicode, paste, sleep):
        clip = MagicMock()
        state = ["original"]
        clip.paste.side_effect = lambda: state[0]
        clip.copy.side_effect = lambda value: state.__setitem__(0, value)
        text = "سلام، الان در حال تست هستیم. Lumynth Voice 123"
        with patch.dict("sys.modules", {"pyperclip": clip}):
            paste_text(text)
        self.assertEqual(clip.copy.call_args_list[0].args, (text,))
        paste.assert_called_once()
        unicode.assert_not_called()
        self.assertEqual(state[0], "original")

    @patch("src.typer.time.sleep")
    @patch("src.typer.windows_paste")
    @patch("src.typer.clipboard_sequence", return_value=7)
    @patch("src.typer.windows_has_nontext_clipboard", return_value=False)
    @patch("src.typer._windows", return_value=True)
    def test_clipboard_changed_never_pastes(self, win, nontext, seq, paste, sleep):
        clip = MagicMock()
        clip.paste.side_effect = ["original", "new unrelated clipboard", "new unrelated clipboard"]
        with patch.dict("sys.modules", {"pyperclip": clip}):
            with self.assertRaisesRegex(RuntimeError, "Clipboard changed"):
                paste_text("سلام")
        paste.assert_not_called()
        self.assertEqual(clip.copy.call_count, 1)

    @patch("src.main.paste_text")
    @patch("src.main.physical_keys_clear", return_value=True)
    def test_worker_sends_one_result(self, keys, paste):
        model = MagicMock()
        model.transcribe.return_value = Transcript("سلام", "fa", -.2)
        d = Dictation(parser().parse_args([]), MagicMock(), model)
        d._process(np.ones(16000), (1,2), "fa")
        paste.assert_called_once()
        self.assertEqual(d.events.get_nowait(), ("done", None))

    @patch("src.main.paste_text")
    def test_worker_rejects_unreliable(self, paste):
        model = MagicMock()
        model.transcribe.return_value = Transcript("bad Latin sentence", "fa", -.2, "wrong script")
        d = Dictation(parser().parse_args([]), MagicMock(), model)
        d._process(np.ones(16000), (1,2), "fa")
        paste.assert_not_called()
        self.assertEqual(d.last_text, "bad Latin sentence")


class LanguageTests(unittest.TestCase):
    def test_catalog(self):
        from src.languages import LANGUAGES, validate_language
        self.assertEqual(len(LANGUAGES), 100)
        for code in ("fa", "tr", "ar", "ja", "de", "yue"):
            self.assertEqual(parser().parse_args(["--language", code]).language, code)
        with self.assertRaises(ValueError):
            validate_language("small", "yue")
        validate_language("large-v3", "yue")
        with self.assertRaises(ValueError):
            validate_language("small.en", "fa")


class ModelManagerTests(unittest.TestCase):
    def test_cache_reuse_all_languages(self):
        import tempfile
        from pathlib import Path
        from src.model_manager import prepare_model
        with tempfile.TemporaryDirectory() as folder:
            for name in ("model.bin", "config.json", "tokenizer.json"):
                (Path(folder) / name).touch()
            utils = MagicMock()
            utils.download_model.return_value = folder
            hub = MagicMock()
            hub.LocalEntryNotFoundError = type("LocalEntryNotFoundError", (Exception,), {})
            with patch.dict("sys.modules", {"faster_whisper.utils": utils, "huggingface_hub.utils": hub}):
                self.assertEqual(prepare_model("large-v3", "fa"), folder)
                self.assertEqual(prepare_model("large-v3", "ja"), folder)
            self.assertEqual(utils.download_model.call_count, 2)
            self.assertTrue(all(c.kwargs["local_files_only"] for c in utils.download_model.call_args_list))

    def test_missing_cache_offline_and_download(self):
        import tempfile
        from pathlib import Path
        from src.model_manager import prepare_model
        with tempfile.TemporaryDirectory() as folder:
            utils = MagicMock()
            hub = MagicMock()
            missing = type("LocalEntryNotFoundError", (Exception,), {})
            hub.LocalEntryNotFoundError = missing
            def download(model, local_files_only):
                if local_files_only:
                    raise missing()
                for name in ("model.bin", "config.json", "tokenizer.json"):
                    (Path(folder) / name).touch()
                return folder
            utils.download_model.side_effect = download
            with patch.dict("sys.modules", {"faster_whisper.utils": utils, "huggingface_hub.utils": hub}):
                with self.assertRaisesRegex(RuntimeError, "not fully cached"):
                    prepare_model("large-v3", "fa", offline=True)
                self.assertEqual(prepare_model("large-v3", "fa"), folder)
            self.assertEqual([c.kwargs["local_files_only"] for c in utils.download_model.call_args_list],
                             [True, True, False])


if __name__ == "__main__":
    unittest.main()
