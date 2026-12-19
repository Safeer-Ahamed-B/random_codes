"""Toothless bilingual listener. Keep speaker verification ahead of both decoders."""
from collections import deque
from difflib import SequenceMatcher
import re
import unicodedata
import numpy as np
import config as c
from core.biometrics import Speaker, load_owner

TOKEN = re.compile(r"[a-zA-Z0-9\u0b80-\u0bff]+")
WAKE = {"toothless", "tooth less", "தூத்தில்லச்", "தூத்திலச்", "டூத்லெஸ்",
        "தூத்லெஸ்", "தூத்திலஸ்", "டூத்லஸ்", "தூர்த்திலச்", "துத்திலாச்",
        "துத்தில்", "தூத்தில்து", "துத்தில்லச்", "டூத்லெஸ்ஸ்"}
APPS = {
    "calculator": ("calculator", "கால்க்கிலேட்டு", "கால்கிலைட்டார்", "கால்குலேட்டர்",
                   "கால்குலேட்டரை", "கால்குலேட்டார்", "கால்க்கிலேட்டார்",
                   "கால்க்கிலேடரு", "கால்கிலிட்டார்", "கால்கிலைடிர்", "கணிப்பான்"),
    "notepad": ("notepad", "நோட்பேட்", "நோட்பேடை"),
    "youtube": ("youtube", "யூடியூப்", "யூட்யூப்"),
    "google": ("google", "கூகுள்", "கூகிள்"),
    "spotify": ("spotify", "ஸ்பாட்டிஃபை", "ஸ்பாட்டிபை"),
    "chrome": ("chrome", "குரோம்", "க்ரோம்"),
    "browser": ("browser", "பிரவுசர்", "உலாவி"),
    "vscode": ("vscode", "visualstudiocode", "விஎஸ்கோடு"),
}
OPEN = ("open", "open pannu", "open pannunga", "openpannu", "openpunny",
        "open பண்ணு", "open பண்ணுங்க", "ஓப்பண் பண்ணு", "ஓப்பன் பண்ணு",
        "ஓபன் பண்ணு", "ஓபன் பண்ணுங்க", "ஓப்பன் பண்ணுங்க", "ஊப்பண் பண்ணு",
        "ஓப்பண்ணு", "ஓபன்", "திற", "திறக்கவும்", "தொர", "தொற", "thora",
        "thira", "eduthu kudu", "எடுத்து கொடு", "திறந்து விடு")


def words(text):
    return " ".join(TOKEN.findall(unicodedata.normalize("NFC", text).casefold()))


def after_wake(text, wake):
    text = unicodedata.normalize("NFC", text).strip()
    target = words(wake)
    if not target:
        return None
    aliases = WAKE if target == "toothless" else {target}
    tokens = list(TOKEN.finditer(text))
    for size in sorted({len(a.split()) for a in aliases}, reverse=True):
        if len(tokens) >= size and " ".join(m[0].casefold() for m in tokens[:size]) in aliases:
            return text[tokens[size-1].end():].strip(" ,.!?:;-…")
    return None


def correct_app(name):
    # Fuzzy matching is restricted to the object of a complete opening request.
    name = re.sub(r"^(?:the|my) | (?:ah|a|ஐ)$", "", words(name))
    if len(name.split()) > 3 or set(name.split()) & {"no", "not", "never", "வேண்டாம்", "வேணாம்"}:
        return None
    name = name.replace(" ", "")
    for app, variants in APPS.items():
        if name in variants:
            return app
    if len(name) < 5:
        return None
    ranks = sorted((max(SequenceMatcher(None, name, v).ratio() for v in variants), app)
                   for app, variants in APPS.items())
    score, app = ranks[-1]
    if score >= .85 and score - ranks[-2][0] >= .08:
        return app
    return None


def known_command(raw):
    key = words(raw)
    if key in {"breathe fire", "breath fire", "fire vidu", "ஃபயர் விடு", "தீ விடு"}:
        return "breathe fire"
    key = re.sub(r"\b(?:please|konjam)\b|கொஞ்சம்", " ", key)
    key = " ".join(key.split())
    for action in sorted(OPEN, key=len, reverse=True):
        if key.startswith(action + " "):
            name = key[len(action)+1:]
        elif key.endswith(" " + action):
            name = key[:-len(action)-1]
        else:
            continue
        app = correct_app(name)
        if app:
            return "open " + app
    return None


def select_command(candidates, wake):
    known, other = set(), []
    for score, text in candidates:
        raw = after_wake(text, wake)
        if raw is None:
            continue
        action = known_command(raw)
        if action:
            known.add(action)
        else:
            other.append((score, raw))
    if len(known) > 1:
        print("Conflicting app or fire requests. Please repeat.", flush=True)
        return None
    if known:
        return next(iter(known))
    # Preserve other commands, macro names and search queries verbatim.
    return max(other, default=(0, None), key=lambda item: item[0])[1]


class Ears:
    def __init__(self):
        from faster_whisper import WhisperModel
        from silero_vad import load_silero_vad
        self.owner = load_owner()
        self.speaker = Speaker()
        self.vad = load_silero_vad()
        self.stt = WhisperModel(str(c.MODELS / c.WHISPER), device="cpu",
                                compute_type="int8", local_files_only=True)

    def capture(self, stop, muted):
        import torch
        import sounddevice as sd
        self.vad.reset_states()
        lead = deque(maxlen=9)
        frames = []
        quiet = 0
        overflow = False
        with sd.InputStream(samplerate=c.RATE, channels=1, device=c.MIC,
                            dtype="float32", blocksize=512) as stream:
            while not stop.is_set() and not muted.is_set():
                data, lost = stream.read(512)
                if lost:
                    return None
                frame = data[:, 0].copy()
                with torch.inference_mode():
                    active = self.vad(torch.from_numpy(frame), c.RATE).item() >= 0.5
                if not frames:
                    lead.append(frame)
                    if active:
                        frames.extend(lead)
                elif len(frames) < 625:
                    frames.append(frame)
                else:
                    overflow = True
                quiet = 0 if active else quiet + 1
                if frames and quiet >= 50:
                    if overflow or len(frames) < 40 + (c.RATE + 511) // 512:
                        return None
                    return np.concatenate(frames[:-40])
        return None

    def recognize(self, audio, state):
        prefs = c.settings()
        try:
            similarity = self.speaker.score(audio, self.owner)
        except ValueError:
            state("REJECTED")
            return None
        print(f"Voice similarity: {similarity:.3f}", flush=True)
        if not similarity >= prefs["voice_threshold"]:
            state("REJECTED")
            return None

        candidates = []
        for lang in ("en", "ta"):
            segments, _ = self.stt.transcribe(
                audio, language=lang, task="transcribe", beam_size=5,
                temperature=0.0, condition_on_previous_text=False
            )
            parts = list(segments)
            text = " ".join(part.text.strip() for part in parts).strip()
            print(f"{lang}: {text}", flush=True)
            if text:
                score = sum(part.avg_logprob for part in parts) / len(parts)
                candidates.append((score, text))

        command = select_command(candidates, prefs["wake_word"])
        if command is not None:
            print("Corrected command:", command, flush=True)
            state("LISTENING")
        else:
            print("No matching wake phrase or ambiguous command.", flush=True)
        return command
