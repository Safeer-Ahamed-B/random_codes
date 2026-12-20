"""Local paths and defaults. Never resolve relative to the startup directory."""
import json
import os
from pathlib import Path
import tempfile
import sys

NVIDIA_PATH = Path(sys.prefix) / "Lib" / "site-packages" / "nvidia"

CUDA_DIRS = [
    NVIDIA_PATH / "cublas" / "bin",
    NVIDIA_PATH / "cudnn" / "bin",
    NVIDIA_PATH / "cuda_runtime" / "bin"
]

os.environ["PATH"] = os.pathsep.join(
    [str(p) for p in CUDA_DIRS if p.exists()]
    + [os.environ.get("PATH", "")]
)

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
ASSETS = ROOT / "assets"
MODELS = ROOT / "models"
PRINT = DATA / "owner_voiceprint.npy"
RATE = 16000
MIC = 1  # set to an integer device index if needed
SPEAKER = "speechbrain/spkrec-ecapa-voxceleb"
WHISPER = "small"
OLLAMA = "qwen2.5:7b"
PIPER = ASSETS / "voices" / "en_US-lessac-medium.onnx"
DEFAULTS = {"wake_word": "toothless", "voice_threshold": 0.75,
            "allow_web": False, "speak": True}
# Only add scripts you have personally reviewed. Fixed Python paths, no arguments.
SCRIPTS = {}


def save(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, mode="w",
                                     encoding="utf8") as f:
        json.dump(obj, f, indent=2, allow_nan=False)
    os.replace(f.name, path)


def read(name, defaults):
    path = DATA / name
    if not path.exists():
        save(path, defaults)
    value = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(value, dict):
        raise ValueError("Invalid " + name)
    return {**defaults, **value}


def settings():
    obj = read("settings.json", DEFAULTS)
    if not 0 < obj["voice_threshold"] <= 1:
        raise ValueError("Invalid threshold")
    return obj
