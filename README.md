# nile-voice

The voice service behind Nile Motion's Voice Studio.

- Version 1: Kokoro makes every voice (narrator and each character), line by line, joined with the script's pauses. Saved voices can mix two Kokoro voices and set speed and pitch.
- `POST /speak` (script + cast in, WAV + line and word timings out), protected by `NILE_VOICE_SECRET`.
- GPU voices (Dia, Qwen3-TTS) are switched off. `NILE_VOICE_GPU=kaggle|modal` is the switch they will use later.
- Model weights are downloaded from Hugging Face on first run and cached. They are never stored here.

## Run
```
sudo apt-get install espeak-ng
pip install torch==2.6.0 --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
python -m unidic download   # Japanese voices only
python -m nile_voice.speak job.json out.wav out-timing.json
uvicorn nile_voice.server:app
```

## Layout
- `nile_voice/`: the service (parser, engines, joiner, API)
- `engines/kokoro`, `engines/dia`, `engines/qwen3-tts`: source code copied from each project, licence kept
- `studio/voicebox`: Voicebox source, the base for the studio screens and engine layout
- `tests/`: offline tests and the real-voice test run by `.github/workflows/voice-test.yml`

## Privacy
This repo is public: it holds code only. Scripts, voice tracks and finished videos are never saved here or in run files; jobs send them straight to private storage. Keys live only in hidden secrets.
