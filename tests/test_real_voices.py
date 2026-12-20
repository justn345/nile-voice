"""Runs on the GitHub runner (needs the Kokoro model from Hugging Face). Checklist items:
every voice plays; a 3-minute script renders; a two-character script with mixed and pitched voices renders."""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from nile_voice.engines import KokoroEngine, RATE
from nile_voice.speak import voice_lines, write_wav
from nile_voice.script import parse_script

OUT = os.environ.get("OUT", "out")
os.makedirs(OUT + "/samples", exist_ok=True)
VOICES = "af_alloy af_aoede af_bella af_heart af_jessica af_kore af_nicole af_nova af_river af_sarah af_sky am_adam am_echo am_eric am_fenrir am_liam am_michael am_onyx am_puck am_santa bf_alice bf_emma bf_isabella bf_lily bm_daniel bm_fable bm_george bm_lewis ef_dora em_alex em_santa ff_siwis hf_alpha hf_beta hm_omega hm_psi if_sara im_nicola jf_alpha jf_gongitsune jf_nezumi jf_tebukuro jm_kumo pf_dora pm_alex pm_santa zf_xiaobei zf_xiaoni zf_xiaoxiao zf_xiaoyi zm_yunjian zm_yunxi zm_yunxia zm_yunyang".split()
SAMPLE = {"a": "Hi, this is how I sound in Nile Motion.", "b": "Hi, this is how I sound in Nile Motion.", "e": "Hola, así suena mi voz.", "f": "Bonjour, voici ma voix.", "h": "नमस्ते, यह मेरी आवाज़ है।", "i": "Ciao, questa è la mia voce.", "j": "こんにちは、これが私の声です。", "p": "Olá, esta é a minha voz.", "z": "你好，这是我的声音。"}
eng = KokoroEngine()
report = {"voices": {}, "failed": []}
for v in VOICES:
    try:
        a = eng.speak(SAMPLE[v[0]], {"base": v})
        ok = len(a) > RATE * 0.5 and float(np.abs(a).max()) > 0.01
        report["voices"][v] = round(len(a) / RATE, 2)
        write_wav(f"{OUT}/samples/{v}.wav", a)
        if not ok:
            report["failed"].append(v)
    except Exception as e:  # noqa: BLE001
        report["failed"].append(f"{v}: {e}")
print("voices:", len(report["voices"]), "failed:", report["failed"])

story = " ".join(["In this world, your shadow does your chores. You point at the dishes, and your shadow washes them."] * 34)
t0 = time.time()
audio, timing = voice_lines(parse_script("NARRATOR: " + story), {"NARRATOR": {"base": "bm_george", "speed": 0.95}})
write_wav(f"{OUT}/three-minutes.wav", audio)
report["long"] = {"seconds": timing["duration"], "took": round(time.time() - t0, 1)}
print("long script:", report["long"])

two = "KID: [tired] Bot, I've been taking notes from this lecture since 1 AM.\nBOT: [flat] How long is it?\nKID: Two hours.\nBOT: [sigh] And you're on?\nKID: [whisper] Minute fourteen. (gap -150)\nBOT: [cheeky] Give me the link."
cast = {"KID": {"base": "af_sky", "mix": {"with": "am_puck", "amount": 0.3}, "speed": 1.08, "pitch": 2}, "BOT": {"base": "am_echo"}}
audio, timing = voice_lines(parse_script(two), cast)
write_wav(f"{OUT}/two-characters.wav", audio)
json.dump(timing, open(f"{OUT}/two-characters-timing.json", "w"))
report["two"] = {"seconds": timing["duration"], "speakers": sorted({l["speaker"] for l in timing["lines"]})}
json.dump(report, open(f"{OUT}/report.json", "w"), indent=1)
print(json.dumps(report["two"]))
assert not report["failed"], report["failed"]
assert report["long"]["seconds"] > 175, report["long"]
