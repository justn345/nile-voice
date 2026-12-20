"""Voice engines. Version 1: Kokoro for every voice, on a normal CPU.

The GPU engines (Dia for one-file dialogue, Qwen3-TTS for designing and cloning voices) sit behind one
switch, NILE_VOICE_GPU, which is off. When it is turned on later, a provider is picked: "kaggle"
(free GPU notebook, batch) or "modal" (needs a Modal token). Neither is built yet, by decision on
20 Dec 2026; the interface is here so adding one changes nothing else.
"""
import os
import numpy as np

RATE = 24000
_pipelines = {}


def _pipeline(lang: str):
    from kokoro import KPipeline  # imported late so tests can run without the model

    if lang not in _pipelines:
        _pipelines[lang] = KPipeline(lang_code=lang, repo_id="hexgrad/Kokoro-82M")
    return _pipelines[lang]


def _style(pipe, base: str, mix=None):
    v = pipe.load_voice(base)
    if mix and mix.get("with"):
        w = min(0.9, max(0.1, float(mix.get("amount", 0.3))))
        v = v * (1 - w) + pipe.load_voice(mix["with"]) * w
    return v


def pitch_shift(audio: np.ndarray, semitones: float) -> np.ndarray:
    """Resample so the pitch moves by `semitones`; Kokoro already spoke at speed/p so length stays right."""
    if not semitones:
        return audio
    p = 2 ** (semitones / 12)
    idx = np.arange(0, len(audio) - 1, p)
    return np.interp(idx, np.arange(len(audio)), audio).astype(np.float32)


class KokoroEngine:
    name = "kokoro"

    def speak(self, text: str, voice: dict, extra_speed: float = 1.0) -> np.ndarray:
        base = voice.get("base", "af_heart")
        pipe = _pipeline(base[0])
        p = 2 ** (float(voice.get("pitch", 0)) / 12)
        speed = max(0.5, min(2.0, float(voice.get("speed", 1)) * extra_speed / p))
        parts = [np.asarray(a, dtype=np.float32) for _, _, a in pipe(text, voice=_style(pipe, base, voice.get("mix")), speed=speed)]
        audio = np.concatenate(parts) if parts else np.zeros(1, dtype=np.float32)
        return pitch_shift(audio, float(voice.get("pitch", 0)))


class GpuEngine:
    """Placeholder for Dia / Qwen3-TTS through Kaggle or Modal. Off in version 1."""

    name = "gpu"

    def __init__(self, provider: str):
        self.provider = provider

    def speak(self, text, voice, extra_speed=1.0):
        raise NotImplementedError("GPU voices are switched off in version 1. Kokoro makes every voice.")


def engine_for(voice: dict):
    if voice.get("engine", "kokoro") != "kokoro" and os.environ.get("NILE_VOICE_GPU") in ("kaggle", "modal"):
        return GpuEngine(os.environ["NILE_VOICE_GPU"])
    return KokoroEngine()
