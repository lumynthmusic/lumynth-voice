import contextlib
import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock

from src.native_engine import (NativeEngine, architecture, check_selection, engine_language,
                               download_asset, DEFAULT_MODEL, MANIFEST, display_engine_message)


class NativeTests(unittest.TestCase):
    def test_branding_only_system_messages(self):
        self.assertEqual(display_engine_message("Hex is ready on USB microphone."),
                         "Lumynth Voice is ready on USB microphone.")
        # Do not rewrite text a user might dictate, such as a product name.
        self.assertEqual(display_engine_message("I use Hex and Lumynth."), "I use Hex and Lumynth.")

    def test_download_labels(self):
        with tempfile.TemporaryDirectory() as root:
            data=b"MZ"
            path=Path(root)/"hex.exe"
            entry={"url":"https://example.test/engine","bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()}
            progress=[]
            with patch("src.native_engine.urllib.request.urlopen",return_value=contextlib.closing(io.BytesIO(data))):
                download_asset(path,entry,progress.append)
            self.assertTrue(any("Lumynth Voice" in item for item in progress))
            self.assertFalse(any("hex.exe" in item for item in progress))
            
    def test_architecture(self):
        self.assertEqual(architecture("AMD64"),"x64")
        self.assertEqual(architecture("ARM64"),"arm64")
        with self.assertRaises(RuntimeError):
            architecture("x86")

    def test_manifest(self):
        for arch in ("x64","arm64"):
            for name in ("hex.exe","hex.com"):
                a = MANIFEST["assets"][arch][name]
                self.assertTrue(a["url"].startswith("https://github.com/anomalyco/hex/releases/download/v3.9.1/"))
                self.assertEqual(len(a["sha256"]),64)
                self.assertGreater(a["bytes"],0)

    def test_download_verified_and_reused(self):
        data=b"MZ synthetic test"
        entry={"url":"https://example.test/engine","bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()}
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/"hex.exe"
            with patch("src.native_engine.urllib.request.urlopen",return_value=contextlib.closing(io.BytesIO(data))) as fetch:
                download_asset(path,entry,lambda _:None)
                self.assertEqual(path.read_bytes(),data)
                download_asset(path,entry,lambda _:None)
                fetch.assert_called_once()

    def test_corrupt_download_not_installed(self):
        data=b"bad"
        entry={"url":"https://example.test/engine","bytes":len(data),"sha256":"0"*64}
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/"hex.exe"
            with patch("src.native_engine.urllib.request.urlopen",return_value=contextlib.closing(io.BytesIO(data))):
                with self.assertRaisesRegex(RuntimeError,"integrity"):
                    download_asset(path,entry,lambda _:None)
            self.assertFalse(path.exists())
            self.assertEqual(list(Path(root).iterdir()),[])

    def test_selection(self):
        check_selection(DEFAULT_MODEL,"fa")
        check_selection("qwen3_asr17_b","fa")
        check_selection(DEFAULT_MODEL,"ja")
        self.assertEqual(engine_language("qwen3_asr17_b","tl"),"fil")
        with self.assertRaises(ValueError):
            check_selection("parakeet_unified_en","fa")

    def test_isolation_and_command(self):
        with tempfile.TemporaryDirectory() as root:
            e=NativeEngine(root,"x64")
            self.assertEqual(e.environment()["HEX_DISABLE_UPDATES"],"1")
            self.assertEqual(e.environment()["HEX_APPLICATION_SUPPORT_DIR"],str(e.support.resolve()))
            self.assertEqual(e.listener_args(DEFAULT_MODEL,"fa","USB mic"),
                             ["listen","--model",DEFAULT_MODEL,"--language","fa","--device","USB mic"])

    def test_settings_contract(self):
        with tempfile.TemporaryDirectory() as root:
            e=NativeEngine(root,"x64")
            def command(args):
                self.assertEqual(args[:2],["settings","apply"])
                config=json.loads(Path(args[2]).read_text())
                self.assertEqual(config["history_retention"],"off")
                self.assertEqual(config["dictation_hotkey"],"ctrl+alt+h")
                self.assertEqual(config["transcription_device"],"cpu")
                self.assertNotIn("screen_vocabulary",config)
            with patch.object(e,"command",side_effect=command):
                e.settings("cpu")
            self.assertEqual(list(e.support.iterdir()),[])

    def test_listener_only_when_verified(self):
        with tempfile.TemporaryDirectory() as root:
            e=NativeEngine(root,"x64")
            with patch.object(e,"model_status",return_value="missing\tunverified\tWhisper"):
                with self.assertRaisesRegex(RuntimeError,"not verified"):
                    e.listen(DEFAULT_MODEL,"fa")
            with patch.object(e,"model_status",return_value="installed\tverified\tWhisper"),patch.object(e,"settings"),patch("src.native_engine.subprocess.Popen") as launch:
                e.listen(DEFAULT_MODEL,"fa")
                self.assertEqual(launch.call_args.args[0],[str(e.exe),"listen","--model",DEFAULT_MODEL,"--language","fa"])

    def test_model_download_command(self):
        with tempfile.TemporaryDirectory() as root:
            e=NativeEngine(root,"x64")
            with patch.object(e,"command") as cmd:
                e.download_model(DEFAULT_MODEL,"fa")
            cmd.assert_called_once_with(["model","install",DEFAULT_MODEL,"--language","fa"])


if __name__=="__main__":
    unittest.main()
