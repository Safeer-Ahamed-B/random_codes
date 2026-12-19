"""Online provisioning only. Run before enrollment."""
from huggingface_hub import snapshot_download, hf_hub_download
from faster_whisper.utils import download_model
from shutil import copyfile
import config as c


if __name__ == "__main__":
    snapshot_download(c.SPEAKER, local_dir=str(c.MODELS / "speaker"),
                      allow_patterns=["*.ckpt", "hyperparams.yaml", "label_encoder.txt"])
    (c.MODELS / "speaker" / "custom.py").touch()  # optional SpeechBrain module
    download_model(c.WHISPER, output_dir=str(c.MODELS / c.WHISPER))
    c.PIPER.parent.mkdir(parents=True, exist_ok=True)
    for suffix in ("", ".json"):
        name = c.PIPER.name + suffix
        source = hf_hub_download("rhasspy/piper-voices",
                                 "en/en_US/lessac/medium/" + name)
        copyfile(source, c.PIPER.parent / name)
    print("Local models prepared. Run enroll_voice.py next.")
