"""Sound: music bed + foley cues + optional voice-over, ducked and loudness-normalised with ffmpeg.

scene.json "audio": {"music": "audio/music.mp3", "music_gain": -6, "music_start": 0,
                     "sfx": [{"file": "audio/sfx/pop.wav", "t": 1.2, "gain": -3}],
                     "vo": [{"file": "audio/vo/line1.mp3", "t": 0.6}],
                     "target_lufs": -14, "mix": "audio/mix.wav"}
Times are film seconds. The agent never listens; it checks numbers (`kukla.py sound <film> --check`).
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

from .scene import load, total_duration


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        raise SystemExit(f"ffmpeg failed: {' '.join(cmd[:6])} ...\n{p.stderr[-1500:]}")
    return p


def build(film: Path) -> Path:
    film = Path(film)
    sc = load(film)
    au = sc.get("audio", {})
    dur = total_duration(sc)
    out = film / au.get("mix", "audio/mix.wav")
    out.parent.mkdir(parents=True, exist_ok=True)
    inputs, filters, mixes = [], [], []
    idx = 0
    if au.get("music"):
        inputs += ["-stream_loop", "-1", "-ss", str(au.get("music_start", 0)), "-i", str(film / au["music"])]
        fo = max(0.0, dur - 1.6)
        filters.append(f"[{idx}:a]atrim=0:{dur},asetpts=N/SR/TB,volume={au.get('music_gain', -6)}dB,"
                       f"afade=t=in:d=0.6,afade=t=out:st={fo}:d=1.6,aformat=sample_rates=48000:channel_layouts=stereo[mus]")
        idx += 1
    sfx_labels = []
    for k, s in enumerate(au.get("sfx", [])):
        inputs += ["-i", str(film / s["file"])]
        ms = int(round(s["t"] * 1000))
        filters.append(f"[{idx}:a]volume={s.get('gain', 0)}dB,aformat=sample_rates=48000:channel_layouts=stereo,adelay={ms}|{ms}[s{k}]")
        sfx_labels.append(f"[s{k}]")
        idx += 1
    vo_labels = []
    for k, v in enumerate(au.get("vo", [])):
        inputs += ["-i", str(film / v["file"])]
        ms = int(round(v["t"] * 1000))
        filters.append(f"[{idx}:a]volume={v.get('gain', 0)}dB,aformat=sample_rates=48000:channel_layouts=stereo,adelay={ms}|{ms}[v{k}]")
        vo_labels.append(f"[v{k}]")
        idx += 1
    if not inputs:
        raise SystemExit("scene.json audio has no music, sfx or vo")
    if vo_labels:
        filters.append(f"{''.join(vo_labels)}amix=inputs={len(vo_labels)}:normalize=0,asplit=2[vo][vokey]")
        if au.get("music"):
            filters.append("[mus][vokey]sidechaincompress=threshold=0.04:ratio=6:attack=20:release=400[musd]")
            mixes.append("[musd]")
        mixes.append("[vo]")
    elif au.get("music"):
        mixes.append("[mus]")
    mixes += sfx_labels
    tgt = au.get("target_lufs", -14)
    filters.append(f"{''.join(mixes)}amix=inputs={len(mixes)}:normalize=0:duration=longest,atrim=0:{dur},"
                   f"loudnorm=I={tgt}:TP=-1.5:LRA=11,aresample=48000[out]")
    run(["ffmpeg", "-y", *inputs, "-filter_complex", ";".join(filters), "-map", "[out]", "-ac", "2", str(out)])
    sc.setdefault("audio", {})["mix"] = str(out.relative_to(film))
    (film / "scene.json").write_text(json.dumps(sc, indent=2, ensure_ascii=False))
    return out


def measure(path: Path) -> dict:
    p = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", "ebur128=peak=true,silencedetect=n=-50dB:d=1.0",
                        "-f", "null", "-"], capture_output=True, text=True)
    e = p.stderr
    i = re.findall(r"I:\s+(-?[\d.]+) LUFS", e)
    tp = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", e)
    sil = re.findall(r"silence_start: ([\d.]+)", e)
    return {"lufs": float(i[-1]) if i else None, "true_peak": float(tp[-1]) if tp else None, "silences_from": [float(s) for s in sil]}
