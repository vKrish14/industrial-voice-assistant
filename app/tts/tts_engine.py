from __future__ import annotations

import re
import threading
import wave

from piper import PiperVoice
from app.config.settings import PIPER_MODEL

_lock=threading.Lock()
_voice:PiperVoice|None=None


def speakable_text(answer: dict) -> str:
    parts=[answer.get("summary","")]
    causes=answer.get("possible_causes",[])
    if causes:
        parts.append("Possible causes: "+". ".join(c.get("cause","") for c in causes))
    checks=answer.get("recommended_checks",[])
    if checks:
        parts.append("Recommended checks: "+". ".join(checks))
    if answer.get("general_information"):
        parts.append(answer["general_information"])
    if answer.get("limitations"):
        parts.append(answer["limitations"])
    return re.sub(r"\s+"," "," ".join(parts)).strip()[:2200]


def render_wav(text: str, destination: str) -> None:
    global _voice
    if not text.strip():
        raise ValueError("Nothing to speak")
    with _lock:
        if not PIPER_MODEL.is_file():
            raise FileNotFoundError(f"Local Piper voice missing: {PIPER_MODEL}. Run scripts\\setup.ps1 while online.")
        if _voice is None:
            _voice=PiperVoice.load(str(PIPER_MODEL))
        with wave.open(destination,"wb") as wav_file:
            _voice.synthesize_wav(text,wav_file)
