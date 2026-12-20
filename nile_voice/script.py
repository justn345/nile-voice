"""Script parsing shared by the service and tests (mirrors src/lib/voices.ts in nile-motion)."""
import re

EMOTION_SPEED = {"neutral": 1, "happy": 1.05, "excited": 1.12, "annoyed": 1.04, "whisper": 0.9, "sad": 0.9, "curious": 1, "sarcastic": 0.97}
TAGS = [
    (r"excit|hype|shout|yell|cheer", "excited"),
    (r"happy|laugh|cheek|smug|proud|warm", "happy"),
    (r"annoy|frustrat|angry|tired|exhaust", "annoyed"),
    (r"whisper|quiet|soft", "whisper"),
    (r"sad|defeat|sigh|cry|nervous|worr|scared|anxious", "sad"),
    (r"curious|confus|wonder|surpris|shock", "curious"),
    (r"sarcas|flat|deadpan|dry|unimpress", "sarcastic"),
]
SPEAKER = re.compile(r"^(?:SKIT\s*[—–-]\s*)?([A-Z][A-Z0-9 _.'-]{0,24}?)\s*:\s*(.+)$")


def split_long(text: str, limit: int = 500):
    """Long paragraphs become several lines at sentence ends, so nothing is cut off."""
    if len(text) <= limit:
        return [text] if text else []
    parts, cur = [], ""
    for s in re.findall(r"[^.!?…]+[.!?…]*[\"”')\]]*\s*", text) or [text]:
        while len(s) > limit:
            cut = s.rfind(" ", 0, limit) if s.rfind(" ", 0, limit) > 0 else limit
            parts.append(s[:cut].strip())
            s = s[cut:]
        if len(cur) + len(s) > limit and cur:
            parts.append(cur.strip())
            cur = ""
        cur += s
    if cur.strip():
        parts.append(cur.strip())
    return parts


def parse_script(script: str):
    lines, last = [], "NARRATOR"
    for raw in script.replace("\r", "").split("\n"):
        line = raw.strip()
        if not line:
            continue
        if re.match(r"^\[?chapter\b", line, re.I) or line.startswith("#"):
            last = "NARRATOR"
            continue
        m = SPEAKER.match(line)
        speaker = last
        if m:
            speaker, line = re.sub(r"\s+", " ", m.group(1).strip()), m.group(2)
        last = speaker
        gap = 250 if lines else 0
        g = re.search(r"\(gap\s*(-?\d{1,4})\)", line, re.I)
        if g:
            gap = max(-800, min(3000, int(g.group(1))))
        emotion = "neutral"
        for tag in re.findall(r"\[[^\]]{1,30}\]", line):
            t = tag.lower()
            if "long pause" in t:
                gap = max(gap, 900)
            elif "pause" in t:
                gap = max(gap, 450)
            else:
                for rx, e in TAGS:
                    if re.search(rx, t):
                        emotion = e
                        break
        text = re.sub(r"\s+", " ", re.sub(r"\[[^\]]{1,30}\]", " ", re.sub(r"\(gap\s*-?\d{1,4}\)", "", line, flags=re.I))).strip()
        for i, part in enumerate(split_long(text)):
            lines.append({"n": len(lines) + 1, "speaker": speaker, "text": part, "emotion": emotion, "gap_ms": gap if i == 0 else 150, "speed": 1.0})
    return lines[:2000]
