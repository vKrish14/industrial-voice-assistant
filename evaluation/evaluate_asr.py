from __future__ import annotations

import csv
import re
import statistics
import sys
import time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
PROJECT=ROOT.parent.parent
TEST_AUDIO=PROJECT/"software"/"testdata"/"audio"
OUT=ROOT/"evaluation"/"asr_results.csv"

from app.asr.oido_engine import transcribe


def normalize(s): return re.findall(r"[a-z0-9]+",s.lower())


def edit_distance(a,b):
    prev=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        row=[i]
        for j,y in enumerate(b,1): row.append(min(row[-1]+1,prev[j]+1,prev[j-1]+(x!=y)))
        prev=row
    return prev[-1]


def main():
    refs=list(csv.DictReader((ROOT/"evaluation"/"asr_questions.csv").open(encoding="utf-8-sig",newline="")))
    results=[]
    for row in refs:
        path=TEST_AUDIO/row["audio_file"]
        if not path.is_file(): raise FileNotFoundError(path)
        start=time.perf_counter();actual,seconds,normalized=transcribe(path);wall=time.perf_counter()-start
        ref=normalize(row["expected_transcript"]);hyp=normalize(actual);errors=edit_distance(ref,hyp)
        results.append({"audio_file":path.name,"expected_transcript":row["expected_transcript"],"actual_transcript":actual,"reference_words":len(ref),"edit_errors":errors,"wer":round(errors/max(1,len(ref)),4),"asr_cli_seconds":round(seconds,3),"total_wall_seconds":round(wall,3),"normalized_wav":Path(normalized).name})
    with OUT.open("w",encoding="utf-8",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=results[0].keys());writer.writeheader();writer.writerows(results)
    words=sum(r["reference_words"] for r in results);errors=sum(r["edit_errors"] for r in results)
    print(f"ASR samples={len(results)}; corpus WER={errors}/{words}={errors/max(1,words):.4f}; mean CLI latency={statistics.mean(r['asr_cli_seconds'] for r in results):.3f}s; median total wall={statistics.median(r['total_wall_seconds'] for r in results):.3f}s")
    for row in results: print(f"{row['audio_file']}: WER={row['wer']:.3f}; transcript={row['actual_transcript']}; CLI={row['asr_cli_seconds']}s")


if __name__=="__main__": main()
