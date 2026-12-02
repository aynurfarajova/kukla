"""Hybrid rig: cut a generated puppet into movable parts (ears, arms, tail, scarf end ...) plus swap overlays
(blink, mouth). Small motions then live in code, so one image animates for seconds without new generations.

Parts come from SAM 3 masks (text prompt per part) or any mask PNG. Under each part the body is filled
(closing + inpaint) so a rotated part never reveals a hole. Each part pivots where it touches the body.
"""
from __future__ import annotations

import json
from pathlib import Path

import cv2
import numpy as np

from .assets import load_rgba, save_rgba, anchors, bbox_of


def _mask(p, shape) -> np.ndarray:
    m = cv2.imread(str(p), cv2.IMREAD_UNCHANGED)
    if m is None:
        raise SystemExit(f"cannot read mask {p}")
    if m.ndim == 3:
        m = m[..., 3] if m.shape[2] == 4 and m[..., 3].min() < 250 else cv2.cvtColor(m[..., :3], cv2.COLOR_BGR2GRAY)
    m = cv2.resize(m, (shape[1], shape[0]), interpolation=cv2.INTER_LINEAR).astype(np.float32) / 255.0
    return (m > 0.5).astype(np.float32)


def build(base_png, parts: dict[str, str], out_dir, z: dict[str, str] | None = None, feather=1.5, fill_px=None):
    """parts = {name: mask_path}. Writes body.png, <name>.png and rig.json into out_dir."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    base = load_rgba(base_png)
    H, W = base.shape[:2]
    alpha = base[..., 3]
    body_rgb = base[..., :3].copy()
    body_a = alpha.copy()
    an = anchors(alpha)
    fill_px = fill_px or max(9, int(an["height"] * 0.09))
    rig = {"base": "body.png", "size": [W, H], "foot": an["foot"], "height": an["height"], "parts": []}
    union = np.zeros((H, W), np.float32)
    masks = {}
    for name, mp in parts.items():
        m = _mask(mp, (H, W)) * (alpha > 0.3)
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        # take the part's soft fringe with it, or a ghost outline stays on the body
        m = cv2.dilate(m, np.ones((7, 7), np.uint8)) * (alpha > 0.02)
        if m.sum() < 25:
            print(f"warning: part {name} mask is empty, skipped")
            continue
        masks[name] = m
        union = np.maximum(union, m)
    rest = alpha * (1 - union)
    for name, m in masks.items():
        soft = cv2.GaussianBlur(m, (0, 0), feather)
        part = np.dstack([base[..., :3], alpha * np.clip(soft * 1.4, 0, 1)])
        x0, y0, x1, y1 = bbox_of(part[..., 3])
        x0, y0, x1, y1 = max(0, x0 - 4), max(0, y0 - 4), min(W, x1 + 4), min(H, y1 + 4)
        save_rgba(part[y0:y1, x0:x1], out / f"{name}.png")
        # pivot: where the part touches the rest of the puppet
        ring = cv2.dilate(m, np.ones((7, 7), np.uint8)) * (1 - m) * (rest > 0.5)
        ys, xs = np.nonzero(ring)
        if len(ys) < 5:
            ys0, xs0 = np.nonzero(m)
            cy, cx = an["center"][1], an["center"][0]
            k = np.argmin((ys0 - cy) ** 2 + (xs0 - cx) ** 2)
            piv = [float(xs0[k]), float(ys0[k])]
            print(f"warning: part {name} does not touch the body; pivot set to its nearest point")
        else:
            piv = [float(xs.mean()), float(ys.mean())]
        # fill the body under the part: local convex hull of the rest of the puppet around the part
        rest_m = (rest > 0.5).astype(np.uint8)
        pad_ = int(an["height"] * 0.12)
        wx0, wy0, wx1, wy1 = max(0, x0 - pad_), max(0, y0 - pad_), min(W, x1 + pad_), min(H, y1 + pad_)
        win = np.zeros((H, W), np.uint8)
        win[wy0:wy1, wx0:wx1] = rest_m[wy0:wy1, wx0:wx1]
        k_, lab_, st_, _ = cv2.connectedComponentsWithStats(win, 8)
        hole = np.zeros((H, W), bool)
        if k_ > 1:
            touch = [j for j in range(1, k_) if (lab_[ring > 0] == j).any()] or [1 + int(np.argmax(st_[1:, cv2.CC_STAT_AREA]))]
            pts = np.column_stack(np.nonzero(np.isin(lab_, touch)))[:, ::-1].astype(np.int32)
            hull = np.zeros((H, W), np.uint8)
            cv2.fillConvexPoly(hull, cv2.convexHull(pts), 1)
            near = np.zeros((H, W), np.uint8)
            cv2.circle(near, (int(piv[0]), int(piv[1])), int(an["height"] * 0.4), 1, -1)
            hole = (hull * m * near) > 0.5
        rig["parts"].append({"id": name, "img": f"{name}.png", "x": x0, "y": y0,
                             "pivot": [round(piv[0], 1), round(piv[1], 1)],
                             "z": (z or {}).get(name, "front"), "fill_px": int(hole.sum())})
        body_a = body_a * (1 - m)
        if hole.any():
            body_a[hole] = 1.0
            known = (rest > 0.5) & (m < 0.5)
            # sample the colour the part sits on (median at the joint), so a nearby scarf or eye doesn't bleed in
            ys_, xs_ = np.nonzero(ring > 0)
            if len(ys_) > 10:
                c0 = np.median(base[ys_, xs_, :3], axis=0)
                near_col = known & (np.abs(base[..., :3] - c0).max(axis=2) < 0.22)
                if near_col.sum() > 200:
                    known = near_col
            body_rgb[hole] = fill_from(base[..., :3], known)[hole]
    save_rgba(np.dstack([body_rgb, body_a]), out / "body.png")
    (out / "rig.json").write_text(json.dumps(rig, indent=2))
    return rig


def fill_from(rgb: np.ndarray, known: np.ndarray, scales=(2, 5, 11, 25, 60)) -> np.ndarray:
    """Fill unknown pixels with nearby known colours (normalised convolution, coarse to fine).
    Soft and texture-free, which reads as felt or paper behind a part that barely moves."""
    w = known.astype(np.float32)
    out = np.zeros_like(rgb)
    filled = np.zeros(w.shape, bool)
    for s in scales:
        num = cv2.GaussianBlur(rgb * w[..., None], (0, 0), s)
        den = cv2.GaussianBlur(w, (0, 0), s)
        ok = (den > 1e-3) & ~filled
        out[ok] = num[ok] / den[ok][..., None]
        filled |= ok
    out[known] = rgb[known]
    return out


def overlay(base_png, variant_png, out_png, box=None, thr=0.07, grow=6):
    """Swap overlay from an edited copy of the same image (eyes closed, mouth open ...).
    Only the region that changed (inside box, if given) is kept; returns its placement in base pixels."""
    b = load_rgba(base_png)
    v = load_rgba(variant_png)
    if v.shape[:2] != b.shape[:2]:
        v = cv2.resize(v, (b.shape[1], b.shape[0]), interpolation=cv2.INTER_AREA)
    d = np.abs(v[..., :3] - b[..., :3]).max(axis=2) * (b[..., 3] > 0.5)
    d = cv2.GaussianBlur(d, (0, 0), 1.5)
    m = (d > thr).astype(np.uint8)
    if box:
        bx = np.zeros_like(m)
        x0, y0, x1, y1 = map(int, box)
        bx[y0:y1, x0:x1] = 1
        m = m * bx
    m = cv2.dilate(m, np.ones((grow * 2 + 1, grow * 2 + 1), np.uint8))
    if m.sum() == 0:
        raise SystemExit("variant shows no change in that region; regenerate the variant")
    soft = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 2.5)
    ov = np.dstack([v[..., :3], np.clip(soft * 1.3, 0, 1) * b[..., 3]])
    x0, y0, x1, y1 = bbox_of(ov[..., 3])
    save_rgba(ov[y0:y1, x0:x1], out_png)
    frac = m.sum() / max(1, (b[..., 3] > 0.5).sum())
    if frac > 0.25:
        print(f"warning: {frac:.0%} of the puppet changed; the edit drifted. Pass --box or regenerate.")
    return {"img": Path(out_png).name, "x": x0, "y": y0}
