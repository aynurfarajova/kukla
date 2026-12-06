"""Style packs and prompt filling. Prompts only come from a style's templates; the agent fills slots."""
from __future__ import annotations

import json
import re
from pathlib import Path

from . import STYLES

ASPECTS = {"landscape": ("16:9", 1920, 1080), "portrait": ("9:16", 1080, 1920), "square": ("1:1", 1080, 1080),
           "feed": ("4:5", 1080, 1350)}


def styles() -> list[dict]:
    out = []
    for p in sorted(STYLES.glob("*/style.json")):
        out.append(json.loads(p.read_text()))
    return out


def style(sid: str) -> dict:
    p = STYLES / sid / "style.json"
    if not p.exists():
        raise SystemExit(f"unknown style {sid!r}; available: {', '.join(s['id'] for s in styles())}")
    return json.loads(p.read_text())


def fill(st: dict, kind: str, **slots) -> str:
    tpl = st["templates"][kind]
    base = {"material": st["material"], "camera": st["camera"]}
    if kind == "character":                      # turntable characters ask for a straight front view
        base["view"] = "front three-quarter view"
    if "light" in slots and slots["light"] in st.get("light", {}):
        slots["light"] = st["light"][slots["light"]]
    if slots.get("light"):
        slots["light"] = slots["light"][0].upper() + slots["light"][1:]
    base.update({k: v for k, v in slots.items() if v is not None})
    missing = sorted(set(re.findall(r"{(\w+)}", tpl)) - set(base))
    if missing:
        raise SystemExit(f"template {kind!r} needs slots: {', '.join(missing)}")
    # two passes: slot values may contain {material}
    txt = tpl.format(**base)
    return txt.format(**base) if "{" in txt else txt


def grid_for(n: int) -> tuple[int, int]:
    return {1: (1, 1), 2: (1, 2), 3: (1, 3), 4: (2, 2), 6: (2, 3), 8: (2, 4), 9: (3, 3), 12: (3, 4)}.get(n, (2, (n + 1) // 2))


def poses_text(poses: list[str]) -> str:
    return "; ".join(f"({i + 1}) {p}" for i, p in enumerate(poses))
