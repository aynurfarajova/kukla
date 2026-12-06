"""scene.json: load, resolve assets, lint. The Remotion engine renders exactly what this file says."""
from __future__ import annotations

import json
from pathlib import Path

SAFE = {   # fractions of the frame kept clear of platform UI (TikTok / Reels / Shorts)
    "reels": {"top": 0.11, "bottom": 0.22, "left": 0.05, "right": 0.15},
    "none": {"top": 0.04, "bottom": 0.06, "left": 0.04, "right": 0.04},
}


def load(film: Path) -> dict:
    p = Path(film) / "scene.json"
    if not p.exists():
        raise SystemExit(f"no scene.json in {film}")
    return json.loads(p.read_text())


def total_duration(sc: dict) -> float:
    d = sum(s["dur"] for s in sc["shots"])
    # transitions overlap the previous shot
    d -= sum(s.get("in", {}).get("dur", 0) for s in sc["shots"][1:] if s.get("in", {}).get("kind") not in (None, "cut"))
    if sc.get("end_card"):
        d += sc["end_card"].get("dur", 2.5)
    return round(d, 3)


def events(layer: dict) -> list[float]:
    ev = []
    for k in layer.get("track", []):
        ev.append(k["t"])
    for k in layer.get("cells", []) if isinstance(layer.get("cells"), list) else []:
        ev.append(k["t"])
    for part in layer.get("rig", {}).values():
        ev += [k["t"] for k in part.get("keys", [])]
    cy = layer.get("cycle")
    if cy:
        t, end = cy.get("from", 0), min(cy.get("to", 1e9), 600)
        while t < end:
            ev.append(t)
            t += 1.0
    for ov in layer.get("overlays", {}).values():
        ev += list(ov.get("times", []))
    return sorted(ev)


def lint(film: Path) -> list[str]:
    film = Path(film)
    sc = load(film)
    F = sc["film"]
    W, H = F["width"], F["height"]
    short = min(W, H)
    msgs = []
    assets = sc.get("assets", {})
    for aid, a in assets.items():
        for key in ("src", "depth"):
            if a.get(key) and not (film / a[key]).exists():
                msgs.append(f"ERROR asset {aid}: missing file {a[key]}")
        if a.get("dir"):
            d = film / a["dir"]
            for c in a.get("cells", []):
                if not (d / c).exists():
                    msgs.append(f"ERROR asset {aid}: missing cell {c}")
            if a["type"] == "turntable":
                for v in a.get("views", []):
                    if not (d / v["img"]).exists():
                        msgs.append(f"ERROR asset {aid}: missing view {v['img']}")
            if a["type"] == "rig":
                for p in [a["base"]] + [x["img"] for x in a["parts"]] + [o["img"] for o in a.get("overlays", {}).values()]:
                    if not (d / p).exists():
                        msgs.append(f"ERROR asset {aid}: missing {p}")
    safe = SAFE[F.get("safe", "none")]
    for i, s in enumerate(sc["shots"]):
        sid = s.get("id", f"shot{i}")
        tr = s.get("in", {})
        if tr.get("dur", 0) >= s["dur"]:
            msgs.append(f"ERROR {sid}: transition longer than the shot")
        if tr.get("kind") == "blob_wipe" and tr.get("asset") not in assets:
            msgs.append(f"ERROR {sid}: blob_wipe needs a texture asset")
        alive = False
        actors = [l for l in s["layers"] if l["kind"] == "actor"]
        for l in s["layers"]:
            if l.get("asset") and l["asset"] not in assets:
                msgs.append(f"ERROR {sid}: unknown asset {l['asset']}")
            if l["kind"] in ("sprites", "turntable", "video") or l.get("cycle") or l.get("rig") or l.get("idle"):
                alive = True
        if not alive:
            msgs.append(f"WARN {sid}: nothing moves on its own (add idle breathing, a rig wave, sprites or a cycle)")
        for l in actors:
            hero_px = l["h"] * H
            share = hero_px / short
            if share < 0.28 and not l.get("extra"):
                msgs.append(f"WARN {sid}: actor {l['asset']} is small ({share:.0%} of the short side; aim >= 30%)")
            win = l.get("show") or [0.0, s["dur"]]          # judge holds only while the layer is on screen
            ev = [max(0.0, win[0])] + [e for e in events(l) if win[0] <= e <= win[1]] + [min(s["dur"], win[1])]
            gaps = [b - a for a, b in zip(ev, ev[1:])]
            if gaps and max(gaps) > 2.2:
                msgs.append(f"WARN {sid}: {l['asset']} has a {max(gaps):.1f}s stretch with no new action; "
                            f"add a beat (look, blink, ear flick, step)")
            x = l.get("x", 0.5)
            if F.get("safe") == "reels" and not (safe["left"] < x < 1 - safe["right"]):
                msgs.append(f"WARN {sid}: actor centre x={x:.2f} sits under the platform UI")
    for c in sc.get("captions", []):
        y = c.get("y", 1 - safe["bottom"] - 0.04)
        if y > 1 - safe["bottom"]:
            msgs.append(f"WARN caption '{c['text'][:24]}' is inside the bottom UI strip")
    msgs.append(f"INFO duration {total_duration(sc):.2f}s, {len(sc['shots'])} shots, {W}x{H}@{F.get('fps', 24)} on {F.get('on', 2)}s")
    return msgs
