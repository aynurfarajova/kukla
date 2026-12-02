"""Self-review from stills: contact sheet, cut frames, safe-zone overlay and measurable defects."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from .scene import SAFE, load


def frames_at(video: Path, times: list[float], out_dir: Path, prefix: str, width=640) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    outs = []
    for i, t in enumerate(times):
        p = out_dir / f"{prefix}_{i:02d}_{t:05.2f}.jpg"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{max(0, t):.3f}", "-i", str(video), "-frames:v", "1",
                        "-vf", f"scale={width}:-2", str(p)], check=True)
        outs.append(p)
    return outs


def tile(paths: list[Path], out: Path, cols=4, label=True):
    ims = [Image.open(p) for p in paths]
    w, h = ims[0].size
    rows = (len(ims) + cols - 1) // cols
    sheet = Image.new("RGB", (w * cols, h * rows), (20, 20, 20))
    d = ImageDraw.Draw(sheet)
    for i, (im, p) in enumerate(zip(ims, paths)):
        r, c = divmod(i, cols)
        sheet.paste(im, (c * w, r * h))
        if label:
            d.text((c * w + 6, r * h + 4), p.stem.split("_")[-1] + "s", fill=(255, 230, 0))
    sheet.save(out, quality=88)
    return out


def review(film: Path, video: Path) -> dict:
    film, video = Path(film), Path(video)
    sc = load(film)
    out = film / "out" / "review"
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video)],
                               capture_output=True, text=True).stdout.strip())
    n = 16
    contact = frames_at(video, [dur * (i + 0.5) / n for i in range(n)], out, "contact", 480)
    tile(contact, film / "out" / "contact.jpg")
    # frames right before and after every cut / transition
    t, cuts = 0.0, []
    for i, s in enumerate(sc["shots"]):
        tr = s.get("in", {})
        start = t - (tr.get("dur", 0) if i and tr.get("kind") not in (None, "cut") else 0)
        if i:
            cuts += [start - 0.05, start + tr.get("dur", 0) * 0.25, start + tr.get("dur", 0) * 0.5, start + tr.get("dur", 0) + 0.05]
        t = start + s["dur"]
    if cuts:
        tile(frames_at(video, cuts, out, "cut", 480), film / "out" / "cuts.jpg")
    # safe zone overlay on the middle frame
    mid = frames_at(video, [dur * 0.5], out, "safe", 720)[0]
    im = Image.open(mid).convert("RGBA")
    W, H = im.size
    z = SAFE[sc["film"].get("safe", "none")]
    ov = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    red = (255, 0, 60, 90)
    d.rectangle((0, 0, W, H * z["top"]), fill=red)
    d.rectangle((0, H * (1 - z["bottom"]), W, H), fill=red)
    d.rectangle((W * (1 - z["right"]), 0, W, H), fill=red)
    d.rectangle((0, 0, W * z["left"], H), fill=red)
    Image.alpha_composite(im, ov).convert("RGB").save(film / "out" / "safe_zone.jpg")
    # motion: find stretches where the picture does not change (dead holds)
    stats = motion_stats(video, sc["film"].get("fps", 24))
    rep = {"duration": round(dur, 2), "contact": "out/contact.jpg", "cuts": "out/cuts.jpg" if cuts else None,
           "safe_zone": "out/safe_zone.jpg", **stats}
    (film / "out" / "review.json").write_text(json.dumps(rep, indent=2))
    return rep


def motion_stats(video: Path, fps: int) -> dict:
    w, h = 160, 90
    p = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(video), "-vf", f"scale={w}:{h},format=gray", "-f", "rawvideo", "-"],
                       capture_output=True)
    a = np.frombuffer(p.stdout, np.uint8)
    n = a.size // (w * h)
    a = a[: n * w * h].reshape(n, h, w).astype(np.float32)
    diff = np.abs(np.diff(a, axis=0)).mean(axis=(1, 2))
    still = diff < 0.15
    longest, cur, at = 0, 0, 0
    for i, s in enumerate(still):
        cur = cur + 1 if s else 0
        if cur > longest:
            longest, at = cur, i - cur + 1
    black = (a.mean(axis=(1, 2)) < 6).sum()
    jumps = np.nonzero(diff > np.median(diff) * 12 + 8)[0]
    return {"longest_still_s": round(longest / fps, 2), "longest_still_at_s": round(at / fps, 2),
            "black_frames": int(black), "hard_jumps_at_s": [round(j / fps, 2) for j in jumps[:20]]}
