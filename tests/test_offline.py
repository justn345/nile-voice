"""Runs without the model: parsing, joining with gaps and interruptions, pitch and timings."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from nile_voice.script import parse_script
from nile_voice.speak import voice_lines
from nile_voice.engines import RATE, pitch_shift


class Fake:
    def speak(self, text, voice, extra_speed=1.0):
        n = int(len(text.split()) * 0.3 / extra_speed * RATE)
        return np.full(n, 0.1, dtype=np.float32)


s = "KID: [tired] Bot, I've been up since 1 AM.\nBOT: [flat] How long is it?\nKID: Two hours. (gap -200)\nBOT: [long pause] Give me the link."
lines = parse_script(s)
assert [l["speaker"] for l in lines] == ["KID", "BOT", "KID", "BOT"], lines
assert lines[2]["gap_ms"] == -200 and lines[3]["gap_ms"] == 900 and lines[0]["emotion"] == "annoyed"
cast = {"KID": {"base": "af_sky"}, "BOT": {"base": "am_echo"}}
audio, t = voice_lines(lines, cast, engine_override=Fake())
L = t["lines"]
assert L[1]["start"] >= L[0]["end"] + 0.24, L
assert L[2]["start"] < L[1]["end"], "interruption should overlap"
assert abs(L[3]["start"] - (L[2]["end"] + 0.9)) < 0.01
assert len(t["words"]) == sum(len(l["text"].split()) for l in lines)
assert all(w["start"] <= w["end"] for w in t["words"])
a = np.sin(np.arange(RATE) / RATE * 2 * np.pi * 200).astype(np.float32)
assert abs(len(pitch_shift(a, 12)) - RATE / 2) < 2 and len(pitch_shift(a, 0)) == RATE
long = parse_script("NARRATOR: " + " ".join(["In this world, your shadow does your chores."] * 60))
assert len(long) > 1 and sum(len(l["text"]) for l in long) > 2500 and all(len(l["text"]) <= 500 for l in long), [len(l["text"]) for l in long]
print("offline tests ok:", t["duration"], "s,", len(t["words"]), "words")
