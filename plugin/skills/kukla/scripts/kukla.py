#!/usr/bin/env python3
"""kukla: stop-motion puppet films. fal.ai draws, code moves.

Run `python3 kukla.py <command> -h` for each command. Typical order:
  init -> prompt (x N) -> cost -> [user approves] -> gen | jobs --export + ingest -> cutout/slice/rig/bg
  -> catalog -> write scene.json -> lint -> sound -> render --preview -> review -> render
"""
from __future__ import annotations

import argparse
import json
import numpy as np
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kuklalib import ENGINE, VERSION                                     # noqa: E402
from kuklalib import assets as A                                         # noqa: E402
from kuklalib import prompts as P                                        # noqa: E402
from kuklalib import scene as S                                          # noqa: E402
from kuklalib.fal import Job, Queue, MODELS                              # noqa: E402

HOME = Path(os.environ.get("KUKLA_HOME", Path.home() / ".kukla"))


def film_json(film: Path) -> dict:
    p = film / "film.json"
    if not p.exists():
        raise SystemExit(f"{film} is not a kukla film (no film.json); run `kukla.py init` first")
    return json.loads(p.read_text())


def catalog_path(film: Path) -> Path:
    return film / "assets" / "catalog.json"


def register(film: Path, aid: str, entry: dict):
    p = catalog_path(film)
    cat = json.loads(p.read_text()) if p.exists() else {}
    cat[aid] = entry
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(cat, indent=2))
    print(f"asset {aid!r} registered ({entry['type']})")


# ------------------------------------------------------------------ commands
def cmd_styles(a):
    for s in P.styles():
        print(f"{s['id']:<12} {s['name'].get(a.lang, s['name']['en']):<16} {s['one_liner'].get(a.lang, s['one_liner']['en'])}")


def cmd_init(a):
    film = Path(a.film)
    st = P.style(a.style)
    ar, W, H = P.ASPECTS[a.size]
    for d in ("raw", "assets/bg", "assets/cells", "assets/rigs", "assets/props", "assets/fx", "audio/sfx", "audio/vo", "out", "jobs"):
        (film / d).mkdir(parents=True, exist_ok=True)
    fj = {"name": a.name or film.name, "style": st["id"], "size": a.size, "aspect": ar, "width": W, "height": H,
          "duration": a.dur, "lang": a.lang, "budget_usd": a.budget, "kukla": VERSION}
    (film / "film.json").write_text(json.dumps(fj, indent=2, ensure_ascii=False))
    if not (film / "scene.json").exists():
        sc = {"film": {"name": fj["name"], "fps": 24, "on": st["motion"]["on"], "width": W, "height": H, "style": st["id"],
                       "safe": "reels" if a.size == "portrait" else "none", "boil_px": st["motion"]["boil_px"],
                       "breathe": st["motion"]["breathe"]},
              "assets": {}, "shots": [], "grade": st["grade"], "shadow": st["shadow"],
              "caption_style": st["subtitle"], "captions": []}
        (film / "scene.json").write_text(json.dumps(sc, indent=2, ensure_ascii=False))
    print(f"film ready: {film}  style={st['id']}  {W}x{H}  {a.dur}s  budget=${a.budget}")


def cmd_prompt(a):
    film = Path(a.film)
    fj = film_json(film)
    st = P.style(a.style or fj["style"])          # a film may mix styles (a character line-up)
    refs = [r for r in (a.refs or "").split(",") if r]
    slots = {"subject": a.subject, "scene": a.scene, "stage": a.stage, "light": a.light, "view": a.view,
             "change": a.change, "aspect": fj["aspect"]}
    meta = {}
    params = {"resolution": a.res, "output_format": "png"}
    if a.kind == "turnaround":                    # 8 views in one image: the real turn for a turntable
        meta.update({"rows": 2, "cols": 4, "n": 8, "turntable": True})
        params["aspect_ratio"] = "16:9"
    if a.kind == "back":                          # back view for a code-driven turntable
        slots["view"] = a.view or "seen from directly behind"
        meta["turntable"] = "back"
    if a.kind in ("sheet", "closeup", "fx"):
        poses = [p.strip() for p in (a.poses or "").split("|") if p.strip()]
        n = len(poses) or a.n
        rows, cols = (a.rows, a.cols) if a.rows else P.grid_for(n)
        slots.update({"n": n, "rows": rows, "cols": cols, "poses": P.poses_text(poses) if poses else ""})
        meta.update({"rows": rows, "cols": cols, "n": n, "neutral": a.neutral, "poses": poses})
        params["aspect_ratio"] = {1: "1:1", 2: "16:9", 3: "16:9", 4: "16:9"}.get(cols, "16:9") if rows <= 2 else "4:3"
    elif a.kind in ("background", "background_view", "set_variant"):
        params["aspect_ratio"] = fj["aspect"]
    elif a.kind in ("character", "prop"):
        params["aspect_ratio"] = "3:4" if a.kind == "character" else "1:1"
    elif a.kind in ("variant", "back"):
        params["aspect_ratio"] = "auto"
    elif a.kind == "texture":
        params["aspect_ratio"] = fj["aspect"]
    if a.kind in ("sheet", "back", "turnaround", "closeup", "variant", "set_variant", "background_view") and not refs:
        raise SystemExit(f"{a.kind} needs --refs (the character sheet or main background) for consistency")
    text = P.fill(st, a.kind, **{k: v for k, v in slots.items() if v is not None})
    if a.extra:
        text += " " + a.extra
    model = "edit" if refs else "image"
    if a.model:
        model = a.model
    q = Queue(film)
    job = q.add(Job(id=a.id, kind=a.kind, model=model, prompt=text, refs=refs, params=params, meta=meta), replace=a.replace)
    print(f"[{job.id}] {MODELS[model]['endpoint']}  ~${job.estimate():.3f}\n{text}\n")


def cmd_tool(a):
    """Queue a non-generative fal job: cut-out (BiRefNet matting), segmentation (SAM 3) or depth."""
    film = Path(a.film)
    params = {}
    if a.model == "cutout":
        params = {"model": "Matting", "operating_resolution": "2048x2048", "refine_foreground": True}
    elif a.model == "segment":
        if not a.text:
            raise SystemExit("--text is required for segmentation (e.g. 'left ear')")
        params = {"prompt": a.text, "apply_mask": False, "return_multiple_masks": False}
    q = Queue(film)
    job = q.add(Job(id=a.id, kind=a.model, model=a.model, refs=[a.src], params=params,
                    meta={"text": a.text} if a.text else {}), replace=a.replace)
    print(f"[{job.id}] {MODELS[a.model]['endpoint']} ~${job.estimate():.3f}")


def cmd_cost(a):
    q = Queue(Path(a.film))
    fj = film_json(Path(a.film))
    pend = [j for j in q.pending() if not a.only or j.id in a.only.split(",")]
    if not pend:
        print("no pending jobs")
        return
    txt, total = q.cost_table(pend)
    print(txt)
    bud = fj.get("budget_usd")
    if bud and q.spent() + total > bud:
        print(f"  WARNING: spent + estimate exceeds the film budget ${bud}")
    print("\nShow this table to the user and wait for an explicit OK before `gen` / running jobs.")


def cmd_jobs(a):
    q = Queue(Path(a.film))
    jobs = q.ready() if a.ready else q.pending()
    if a.export:
        # references that are outputs of finished jobs are already on fal's CDN: reuse those URLs, no upload
        hosted = {d.out: d.result_url for d in q.jobs if d.status == "done" and d.result_url.startswith("http")}
        out = []
        for j in jobs:
            urls = [hosted.get(r, "<upload " + r + ">") for r in j.refs]
            out.append({"id": j.id, "refs": j.refs, "estimate": j.estimate(), **q.payload(j, urls)})
        print(json.dumps({"token": q.token(q.pending()), "jobs": out}, indent=2, ensure_ascii=False))
    else:
        for j in q.jobs:
            print(f"{j.status:<8} {j.id:<28} {j.kind:<11} refs={','.join(j.refs) or '-'}")


def cmd_gen(a):
    q = Queue(Path(a.film))
    only = a.only.split(",") if a.only else None
    q.run(a.approve, only)


def cmd_ingest(a):
    q = Queue(Path(a.film))
    out = q.ingest(a.id, a.url, a.cost)
    for i, u in enumerate(a.more or [], start=1):
        import urllib.request
        with urllib.request.urlopen(u, timeout=120) as r:
            out.with_name(f"{out.stem}_{i}{out.suffix}").write_bytes(r.read())
    print(f"saved {out}  (spent so far ${q.spent():.2f})")


def cmd_cutout(a):
    rgba = A.load_rgba(a.src)
    out, how = A.matte(rgba, a.method)
    A.save_rgba(out, a.out)
    print(f"{a.out}: {how}; haze {A.haze_ratio(out):.1%}")


def cmd_slice(a):
    film = Path(a.film)
    rgba = A.load_rgba(a.src)
    rgba, how = A.matte_sheet(rgba, a.rows, a.cols)
    print(f"cut-out: {how}")
    cells, warns = A.slice_sheet(rgba, a.rows, a.cols, a.n, "grid" if a.grid else "subject")
    for w in warns:
        print("warning:", w)
    if a.anchor == "body":
        # walk/run cycles: hold the body still and let the legs move, instead of pinning the lowest paw
        cells = [(c, {**an, "foot": [an["center"][0], an["foot"][1]]}) if c is not None else (c, an) for c, an in cells]
    canv, meta = A.normalize_cells(cells, a.neutral)
    d = film / "assets" / ("fx" if a.grid else "cells") / a.name
    d.mkdir(parents=True, exist_ok=True)
    names = []
    for i, c in enumerate(canv):
        if c is None:
            continue
        nm = f"{i:02d}.png"
        A.save_rgba(c, d / nm)
        names.append(nm)
    A.preview(canv, film / "out" / f"slice_{a.name}.jpg", meta, cols=a.cols)
    rel = str(d.relative_to(film))
    if a.grid:
        register(film, a.name, {"type": "sprites", "dir": rel, "cells": names})
    else:
        register(film, a.name, {"type": "cells", "dir": rel, "cells": names, **meta})
    print(f"{len(names)} cells -> {rel}; preview out/slice_{a.name}.jpg (red dot = foot anchor; check every cell)")


def cmd_rig(a):
    from kuklalib import rig as R
    film = Path(a.film)
    parts = dict(p.split("=", 1) for p in a.part)
    z = dict(p.split("=", 1) for p in (a.z or []))
    src = a.base
    rg = A.load_rgba(src)
    if not A.has_alpha(rg):
        rg, how = A.matte(rg)
        print(f"cut-out: {how}")
        tmp = film / "assets" / "rigs" / f"{a.name}_cut.png"
        A.save_rgba(rg, tmp)
        src = tmp
    d = film / "assets" / "rigs" / a.name
    rig = R.build(src, parts, d, z)
    entry = {"type": "rig", "dir": str(d.relative_to(film)), **rig}
    old = json.loads(catalog_path(film).read_text()).get(a.name, {}) if catalog_path(film).exists() else {}
    if old.get("overlays"):
        entry["overlays"] = old["overlays"]
    register(film, a.name, entry)
    for p in rig["parts"]:
        print(f"  part {p['id']}: pivot {p['pivot']} z={p['z']} filled {p['fill_px']} px")


def cmd_overlay(a):
    from kuklalib import rig as R
    film = Path(a.film)
    cat = json.loads(catalog_path(film).read_text())
    ent = cat[a.rig]
    d = film / ent["dir"]
    base_full = a.base or str(film / "assets" / "rigs" / f"{a.rig}_cut.png")
    box = [int(v) for v in a.box.split(",")] if a.box else None
    ov = R.overlay(base_full, a.variant, d / f"ov_{a.name}.png", box)
    ent.setdefault("overlays", {})[a.name] = ov
    register(film, a.rig, ent)


def cmd_bg(a):
    """Fit a generated background to the frame aspect (cover crop) and register it."""
    from PIL import Image
    film = Path(a.film)
    fj = film_json(film)
    W, H = fj["width"], fj["height"]
    im = Image.open(a.src).convert("RGB")
    s = max(W * 1.08 / im.width, H * 1.08 / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x0, y0 = (im.width - round(W * 1.08)) // 2, (im.height - round(H * 1.08)) // 2
    im = im.crop((x0, y0, x0 + round(W * 1.08), y0 + round(H * 1.08)))
    out = film / "assets" / "bg" / f"{a.name}.jpg"
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out, quality=93)
    register(film, a.name, {"type": "image", "src": str(out.relative_to(film))})


def cmd_prop(a):
    film = Path(a.film)
    rgba, _ = A.matte(A.load_rgba(a.src))
    x0, y0, x1, y1 = A.bbox_of(rgba[..., 3])
    rgba = A.pad(rgba[y0:y1, x0:x1], 4)
    out = film / "assets" / "props" / f"{a.name}.png"
    A.save_rgba(rgba, out)
    register(film, a.name, {"type": "image", "src": str(out.relative_to(film)), "size": [rgba.shape[1], rgba.shape[0]]})


def cmd_turntable(a):
    """A puppet that turns on a turntable, in code. Best: an 8-view turnaround sheet (`--sheet`, one drawing every 45°).
    Quick: a front and a back photo (`--front/--back`). Views are swapped, never squashed or stretched."""
    film = Path(a.film)
    out_dir = film / "assets" / "turntables" / a.name
    out_dir.mkdir(parents=True, exist_ok=True)
    if a.sheet:
        rgba, how = A.matte_sheet(A.load_rgba(a.sheet), 2, 4)
        cells, warns = A.slice_sheet(rgba, 2, 4, 8, "grid")
        for w in warns:
            print("WARN", w)
        print(f"cut-out: {how}")
    else:
        cells = []
        for p in (a.front, a.back):
            r, how = A.matte(A.load_rgba(p))
            x0, y0, x1, y1 = A.bbox_of(r[..., 3])
            c = A.pad(r[y0:y1, x0:x1], 6)
            cells.append((c, A.anchors(c[..., 3])))
    pairs = []
    for c, an in cells:
        an = dict(an)
        an["foot"] = [an["center"][0], an["foot"][1]]     # turn about the body's centre line, not the feet
        pairs.append((c, an))
    canv, meta = A.normalize_cells(pairs, 0)
    names = [f"{i:02d}.png" for i in range(len(canv))]
    for cv, n in zip(canv, names):
        A.save_rgba(cv, out_dir / n)
    # Image models do not always keep the asked view order: look at the sheet and pass the real turn, e.g.
    # --order 0,1,2,3,4,5,2m,1m  ("m" = mirrored, to fill a missing side from the opposite one)
    order = [o.strip() for o in (a.order or ",".join(map(str, range(len(names))))).split(",") if o.strip()]
    views = [{"img": names[int(o.rstrip("m"))], **({"mirror": True} if o.endswith("m") else {})} for o in order]
    register(film, a.name, {"type": "turntable", "dir": str(out_dir.relative_to(film)), "views": views,
                            "size": meta["size"], "anchor": meta["anchor"], "ref_h": meta["ref_h"]})
    (film / "out").mkdir(exist_ok=True)
    A.preview(canv, film / "out" / f"turntable_{a.name}.jpg", meta, cols=4)
    print(f"{len(names)} views -> {out_dir.relative_to(film)}; preview out/turntable_{a.name}.jpg (check the order: front, then turning to its left)")


def cmd_catalog(a):
    film = Path(a.film)
    cat = json.loads(catalog_path(film).read_text()) if catalog_path(film).exists() else {}
    sc = S.load(film)
    sc["assets"].update(cat)
    (film / "scene.json").write_text(json.dumps(sc, indent=2, ensure_ascii=False))
    print(f"scene.json assets: {', '.join(sc['assets'])}")


def cmd_lint(a):
    msgs = S.lint(Path(a.film))
    for m in msgs:
        print(m)
    if any(m.startswith("ERROR") for m in msgs):
        sys.exit(1)


def cmd_sound(a):
    from kuklalib import sound as SO
    film = Path(a.film)
    if not a.check:
        out = SO.build(film)
        print(f"mix -> {out}")
    mix = film / S.load(film).get("audio", {}).get("mix", "audio/mix.wav")
    target = Path(a.file) if a.file else mix
    print(json.dumps({"file": str(target), **SO.measure(target)}, indent=2))


def engine_dir() -> Path:
    """Engine with node_modules: in place if installed, else a copy under ~/.kukla/engine."""
    if (ENGINE / "node_modules" / "remotion").exists():
        return ENGINE
    dst = HOME / "engine"
    if not (dst / "node_modules" / "remotion").exists():
        raise SystemExit("render engine not installed: run `python3 kukla.py setup` (needs Node 18+ and network, ~250 MB)")
    return dst


def browser_args() -> list[str]:
    exe = os.environ.get("KUKLA_BROWSER")
    if not exe:
        for c in ["/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell"]:
            if Path(c).exists():
                exe = c
    return [f"--browser-executable={exe}"] if exe else []


def cmd_setup(a):
    dst = HOME / "engine"
    if not shutil.which("node"):
        raise SystemExit("Node.js 18+ is required (macOS: brew install node)")
    if not shutil.which("ffmpeg"):
        raise SystemExit("ffmpeg is required (macOS: brew install ffmpeg)")
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(ENGINE, dst, dirs_exist_ok=True, ignore=shutil.ignore_patterns("node_modules", "out"))
    subprocess.run(["npm", "install", "--no-audit", "--no-fund", "--loglevel=error"], cwd=dst, check=True)
    try:
        import cv2, scipy, rembg  # noqa: F401
    except ImportError:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "opencv-python-headless", "numpy", "pillow", "scipy", "rembg[cpu]"], check=False)
    print(f"engine ready at {dst}")


def cmd_render(a):
    film = Path(a.film).resolve()
    eng = engine_dir()
    if eng != ENGINE:
        shutil.copytree(ENGINE / "src", eng / "src", dirs_exist_ok=True)
    msgs = S.lint(film)
    errs = [m for m in msgs if m.startswith("ERROR")]
    if errs:
        print("\n".join(errs))
        raise SystemExit("fix lint errors before rendering")
    props = json.dumps({"film": film.name})
    fj = film_json(film)
    if a.still is not None:
        out = film / "out" / f"still_{a.still:05.2f}.png"
        fps = S.load(film)["film"].get("fps", 24)
        cmd = ["npx", "remotion", "still", "src/index.ts", "Film", str(out), f"--frame={int(a.still * fps)}",
               f"--public-dir={film.parent}", f"--props={props}", *browser_args()]
        if a.preview:
            cmd.append("--scale=0.5")
    else:
        name = fj["name"] + ("_preview" if a.preview else "")
        out = film / "out" / f"{name}.mp4"
        cmd = ["npx", "remotion", "render", "src/index.ts", "Film", str(out), f"--public-dir={film.parent}", f"--props={props}",
               "--codec=h264", f"--crf={26 if a.preview else 18}", "--pixel-format=yuv420p", *browser_args()]
        if a.preview:
            cmd += ["--scale=0.5"]
        if a.frames:
            cmd.append(f"--frames={a.frames}")
    print("rendering ->", out)
    subprocess.run(cmd, cwd=eng, check=True)
    print(f"done: {out}")


def cmd_review(a):
    from kuklalib import check as C
    film = Path(a.film)
    video = Path(a.video) if a.video else film / "out" / f"{film_json(film)['name']}.mp4"
    rep = C.review(film, video)
    print(json.dumps(rep, indent=2))
    print("Open out/contact.jpg, out/cuts.jpg and out/safe_zone.jpg and judge them before delivering.")


def cmd_placeholder(a):
    from kuklalib import placeholder as PH
    PH.make(Path(a.film))


def main():
    ap = argparse.ArgumentParser(prog="kukla", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("styles"); p.add_argument("--lang", default="en"); p.set_defaults(f=cmd_styles)
    p = sub.add_parser("setup", help="install the Remotion render engine"); p.set_defaults(f=cmd_setup)

    p = sub.add_parser("init"); p.add_argument("film"); p.add_argument("--style", required=True)
    p.add_argument("--size", choices=list(P.ASPECTS), default="portrait"); p.add_argument("--dur", type=float, default=20)
    p.add_argument("--name"); p.add_argument("--lang", default="az"); p.add_argument("--budget", type=float, default=3.0)
    p.set_defaults(f=cmd_init)

    p = sub.add_parser("prompt", help="queue one generation job from a style template")
    p.add_argument("film"); p.add_argument("id")
    p.add_argument("--kind", required=True, choices=["character", "sheet", "turnaround", "back", "closeup", "variant", "set_variant", "background", "background_view", "prop", "fx", "texture"])
    for k in ("subject", "scene", "stage", "light", "view", "change", "poses", "refs", "extra", "model", "style"):
        p.add_argument(f"--{k}")
    p.add_argument("--n", type=int, default=4); p.add_argument("--rows", type=int); p.add_argument("--cols", type=int)
    p.add_argument("--neutral", type=int, default=0); p.add_argument("--res", default="2K", choices=["1K", "2K", "4K"])
    p.add_argument("--replace", action="store_true"); p.set_defaults(f=cmd_prompt)

    p = sub.add_parser("tool", help="queue a cut-out, segmentation or depth job")
    p.add_argument("film"); p.add_argument("id"); p.add_argument("--model", required=True, choices=["cutout", "segment", "depth"])
    p.add_argument("--src", required=True); p.add_argument("--text"); p.add_argument("--replace", action="store_true"); p.set_defaults(f=cmd_tool)
    p = sub.add_parser("cost"); p.add_argument("film"); p.add_argument("--only"); p.set_defaults(f=cmd_cost)
    p = sub.add_parser("jobs"); p.add_argument("film"); p.add_argument("--export", action="store_true"); p.add_argument("--ready", action="store_true"); p.set_defaults(f=cmd_jobs)
    p = sub.add_parser("gen", help="run pending jobs with FAL_KEY (needs the approval token from `cost`)")
    p.add_argument("film"); p.add_argument("--approve", required=True); p.add_argument("--only"); p.set_defaults(f=cmd_gen)
    p = sub.add_parser("ingest", help="save a result produced through the fal MCP")
    p.add_argument("film"); p.add_argument("id"); p.add_argument("url"); p.add_argument("--cost", type=float); p.add_argument("--more", nargs="*")
    p.set_defaults(f=cmd_ingest)

    p = sub.add_parser("cutout"); p.add_argument("src"); p.add_argument("out"); p.add_argument("--method", default="auto", choices=["auto", "isnet", "key"]); p.set_defaults(f=cmd_cutout)
    p = sub.add_parser("slice"); p.add_argument("film"); p.add_argument("src"); p.add_argument("--name", required=True)
    p.add_argument("--rows", type=int, required=True); p.add_argument("--cols", type=int, required=True); p.add_argument("--n", type=int)
    p.add_argument("--neutral", type=int, default=0); p.add_argument("--grid", action="store_true")
    p.add_argument("--anchor", choices=["feet", "body"], default="feet", help="body: walk cycles, the body stays put and the legs move"); p.set_defaults(f=cmd_slice)
    p = sub.add_parser("rig"); p.add_argument("film"); p.add_argument("base"); p.add_argument("--name", required=True)
    p.add_argument("--part", action="append", required=True, help="name=mask.png (repeat)"); p.add_argument("--z", action="append", help="name=back")
    p.set_defaults(f=cmd_rig)
    p = sub.add_parser("overlay"); p.add_argument("film"); p.add_argument("--rig", required=True); p.add_argument("--name", required=True)
    p.add_argument("--variant", required=True); p.add_argument("--base"); p.add_argument("--box"); p.set_defaults(f=cmd_overlay)
    p = sub.add_parser("bg"); p.add_argument("film"); p.add_argument("src"); p.add_argument("--name", required=True); p.set_defaults(f=cmd_bg)
    p = sub.add_parser("prop"); p.add_argument("film"); p.add_argument("src"); p.add_argument("--name", required=True); p.set_defaults(f=cmd_prop)
    p = sub.add_parser("turntable", help="front + back view -> a puppet that spins on a turntable, in code")
    p.add_argument("film"); p.add_argument("--name", required=True); p.add_argument("--sheet", help="8-view turnaround sheet (2x4)")
    p.add_argument("--front"); p.add_argument("--back"); p.add_argument("--order", help="view order, e.g. 0,1,2,3,4,5,2m,1m")
    p.set_defaults(f=cmd_turntable)
    p = sub.add_parser("catalog", help="copy registered assets into scene.json"); p.add_argument("film"); p.set_defaults(f=cmd_catalog)
    p = sub.add_parser("lint"); p.add_argument("film"); p.set_defaults(f=cmd_lint)
    p = sub.add_parser("sound"); p.add_argument("film"); p.add_argument("--check", action="store_true"); p.add_argument("--file"); p.set_defaults(f=cmd_sound)
    p = sub.add_parser("render"); p.add_argument("film"); p.add_argument("--preview", action="store_true")
    p.add_argument("--still", type=float); p.add_argument("--frames"); p.set_defaults(f=cmd_render)
    p = sub.add_parser("review"); p.add_argument("film"); p.add_argument("--video"); p.set_defaults(f=cmd_review)
    p = sub.add_parser("placeholder", help="offline test assets (no fal spend)"); p.add_argument("film"); p.set_defaults(f=cmd_placeholder)

    a = ap.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
