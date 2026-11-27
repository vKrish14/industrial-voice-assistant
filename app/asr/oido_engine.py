from __future__ import annotations

import subprocess
import time
from pathlib import Path

import numpy as np
import soundfile as sf

from app.config.settings import MAX_UPLOAD_BYTES,OIDO_BIN,OIDO_MODEL,RECORDINGS_ROOT


def normalize_wav(source: Path) -> Path:
    if source.stat().st_size>MAX_UPLOAD_BYTES: raise ValueError("Audio file exceeds 32 MiB")
    samples,sr=sf.read(source,dtype="float32",always_2d=True)
    if samples.shape[0]<1600: raise ValueError("Audio is silent or too short; record at least 0.1 seconds")
    samples=samples.mean(axis=1)
    peak=float(np.max(np.abs(samples))) if len(samples) else 0
    rms=float(np.sqrt(np.mean(samples*samples))) if len(samples) else 0
    if peak<0.003 or rms<0.0005: raise ValueError("Recording is silent or too quiet; check the selected microphone")
    if sr!=16000:
        old_x=np.arange(len(samples),dtype=np.float64)/sr
        new_len=round(len(samples)*16000/sr)
        new_x=np.arange(new_len,dtype=np.float64)/16000
        samples=np.interp(new_x,old_x,samples).astype(np.float32)
    destination=RECORDINGS_ROOT / (source.stem+"_16k.wav")
    sf.write(destination,samples,16000,subtype="PCM_16",format="WAV")
    return destination


def transcribe(source: Path) -> tuple[str,float,str]:
    if not OIDO_BIN.is_file() or not OIDO_MODEL.is_file():
        raise FileNotFoundError(f"Oído host CLI/model missing. Checked: {OIDO_BIN} and {OIDO_MODEL}")
    wav=normalize_wav(source)
    if __import__("os").name=="nt" and OIDO_BIN.suffix.lower()==".exe":
        command=[str(OIDO_BIN),str(OIDO_MODEL),str(wav)]
    else:
        command=[str(OIDO_BIN),str(OIDO_MODEL),str(wav)]
    started=time.perf_counter()
    proc=subprocess.run(command,capture_output=True,text=True,timeout=180,check=False)
    elapsed=time.perf_counter()-started
    if proc.returncode:
        raise RuntimeError(f"Oído exited with {proc.returncode}: {proc.stdout}\n{proc.stderr}")
    transcript=""
    for line in proc.stdout.splitlines():
        if "\t" in line: transcript=line.rsplit("\t",1)[1].strip()
    if not transcript or transcript.strip().lower() in {"[blank_audio]","[silence]","<silence>"}:
        raise ValueError("Oído returned an empty or silence transcript; try a clearer recording")
    return transcript,elapsed,str(wav)
