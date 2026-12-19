"""Download model explicitly once; reuse the same weights for every language."""
from pathlib import Path
from src.languages import validate_language


def _complete(path):
    return all((Path(path) / name).is_file() for name in
               ("model.bin", "config.json", "tokenizer.json"))


def prepare_model(model, language, offline=False):
    validate_language(model, language)
    if Path(model).is_dir():
        if not _complete(model):
            raise RuntimeError("Local model directory is incomplete.")
        return str(Path(model).resolve())
    from faster_whisper.utils import download_model
    from huggingface_hub.utils import LocalEntryNotFoundError
    print(f"[Lumynth Voice] Preparing {model} ({language or 'auto'})...", flush=True)
    path = None
    try:
        path = download_model(model, local_files_only=True)
    except LocalEntryNotFoundError:
        pass
    if path is None or not _complete(path):
        if offline:
            raise RuntimeError("Model is not fully cached. Run --download-model while online.")
        path = download_model(model, local_files_only=False)
    if not _complete(path):
        raise RuntimeError("Model download is incomplete. Retry --download-model.")
    print(f"[Lumynth Voice] Model ready: {model}", flush=True)
    return path
