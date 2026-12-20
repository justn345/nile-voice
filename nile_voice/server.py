"""POST /speak: script + cast in, WAV (base64) + line and word timings out. Protected by NILE_VOICE_SECRET."""
import base64
import hmac
import io
import os

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from .script import parse_script
from .speak import voice_lines, write_wav

app = FastAPI(title="nile-voice", docs_url=None, redoc_url=None)


class Job(BaseModel):
    script: str = Field(max_length=60000)
    cast: dict
    mode: str = "line-by-line"


@app.post("/speak")
def speak(job: Job, authorization: str = Header(default="")):
    secret = os.environ.get("NILE_VOICE_SECRET", "")
    if not secret or not hmac.compare_digest(authorization.removeprefix("Bearer "), secret):
        raise HTTPException(status_code=401, detail="Not allowed.")
    lines = parse_script(job.script)
    if not lines:
        raise HTTPException(status_code=400, detail="The script is empty.")
    audio, timing = voice_lines(lines, job.cast)
    buf = io.BytesIO()
    write_wav(buf, audio)
    return {"audio": base64.b64encode(buf.getvalue()).decode(), "mime": "audio/wav", **timing}
