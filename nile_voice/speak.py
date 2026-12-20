"""Voice a script line by line and join it into one track with line and word timings."""
import json
import re
import sys
import wave

import numpy as np

from .engines import RATE, engine_for
from .script import EMOTION_SPEED, parse_script


def _word_times(line):
    words = line["text"].split()
    weights = [max(2, len(re.sub(r"\W", "", w)) + 1) for w in words]
    total = sum(weights) or 1
    span = max(0.05, line["end"] - line["start"])
    t, out = line["start"], []
    for w, k in zip(words, weights):
        d = k / total * span
        out.append({"w": w, "start": round(t, 3), "end": round(t + d, 3), "speaker": line["speaker"]})
        t += d
    return out


def voice_lines(lines, cast, engine_override=None):
    clips = []
    for ln in lines:
        v = cast.get(ln["speaker"])
        if not v:
            raise ValueError(f"No voice for {ln['speaker']}")
        eng = engine_override or engine_for(v)
        clips.append(eng.speak(ln["text"], v, EMOTION_SPEED.get(ln["emotion"], 1) * ln.get("speed", 1)))
    starts, cursor = [], 0
    for i, c in enumerate(clips):
        gap = int(round(lines[i].get("gap_ms", 0) / 1000 * RATE))
        s = max(starts[-1] if starts else 0, cursor + gap)
        starts.append(s)
        cursor = s + len(c)
    total = max([s + len(c) for s, c in zip(starts, clips)] or [1])
    audio = np.zeros(total, dtype=np.float32)
    for s, c in zip(starts, clips):
        audio[s : s + len(c)] += c
    audio = np.clip(audio, -1, 1)
    timed = [{"n": l["n"], "speaker": l["speaker"], "text": l["text"], "start": round(s / RATE, 3), "end": round((s + len(c)) / RATE, 3)} for l, s, c in zip(lines, starts, clips)]
    words = [w for t in timed for w in _word_times(t)]
    return audio, {"engine": "kokoro", "sampleRate": RATE, "duration": round(total / RATE, 3), "lines": timed, "words": words}


def write_wav(path, audio):
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes((np.clip(audio, -1, 1) * 32767).astype("<i2").tobytes())


def main(argv=None):
    """python -m nile_voice.speak job.json out.wav out-timing.json"""
    argv = argv or sys.argv[1:]
    job = json.load(open(argv[0]))
    lines = job.get("lines") or parse_script(job["script"])
    audio, timing = voice_lines(lines, job["cast"])
    write_wav(argv[1], audio)
    json.dump(timing, open(argv[2], "w"))
    print(f"{timing['duration']} s, {len(lines)} lines")


if __name__ == "__main__":
    main()
