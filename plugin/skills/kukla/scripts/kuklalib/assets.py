"""Asset processing: cut-out, haze cleanup, sheet slicing, anchors, previews.

Every puppet image is generated on a flat grey studio background (#8a8a8a), so a local colour key is tried first
(free, keeps soft fibres). When the background is not uniform enough, the cut-out falls back to fal BiRefNet (matting).
"""
from __future__ import annotations

import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw


# ---------------------------------------------------------------- io
def load_rgba(p) -> np.ndarray:
    im = Image.open(p).convert("RGBA")
    return np.asarray(im).astype(np.float32) / 255.0


def save_rgba(arr: np.ndarray, p):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8), "RGBA").save(p)


def has_alpha(a: np.ndarray) -> bool:
    return float((a[..., 3] < 0.98).mean()) > 0.02


# ---------------------------------------------------------------- cut-out
def border_stats(rgb: np.ndarray, w=12):
    b = np.concatenate([rgb[:w].reshape(-1, 3), rgb[-w:].reshape(-1, 3), rgb[:, :w].reshape(-1, 3), rgb[:, -w:].reshape(-1, 3)])
    med = np.median(b, axis=0)
    spread = float(np.percentile(np.linalg.norm(b - med, axis=1), 90))
    return med, spread


def key_flat(rgba: np.ndarray, lo=None, hi=None):
    """Soft colour key against a flat studio background. Returns (rgba_out, quality 0..1)."""
    rgb = rgba[..., :3]
    bg, spread = border_stats(rgb)
    lab = cv2.cvtColor((rgb * 255).astype(np.uint8), cv2.COLOR_RGB2LAB).astype(np.float32)
    bgl = cv2.cvtColor((bg.reshape(1, 1, 3) * 255).astype(np.uint8), cv2.COLOR_RGB2LAB).astype(np.float32)[0, 0]
    # chroma weighs more than lightness: soft contact shadows on grey should go, grey-ish puppets should stay
    d = np.sqrt(((lab[..., 0] - bgl[0]) * 0.55) ** 2 + (lab[..., 1] - bgl[1]) ** 2 + (lab[..., 2] - bgl[2]) ** 2)
    lo = lo if lo is not None else max(6.0, spread * 255 * 0.18 + 4)
    hi = hi if hi is not None else lo + 16
    a = np.clip((d - lo) / (hi - lo), 0, 1)
    a = keep_main(a)
    a = cv2.GaussianBlur(a, (0, 0), 0.6)
    out = despill(rgb, a, bg)
    quality = float(np.clip(1 - spread * 6, 0, 1))
    return np.dstack([out, a]), quality


def despill(rgb, a, bg):
    """Remove background colour bleeding into semi-transparent edge pixels (un-premultiply against bg)."""
    aa = np.clip(a, 0.05, 1)[..., None]
    fg = (rgb - (1 - aa) * bg) / aa
    w = np.clip((a - 0.02) / 0.6, 0, 1)[..., None]       # only fix the soft edge
    return np.clip(rgb * w + fg * (1 - w), 0, 1) * (a[..., None] > 0) + rgb * (a[..., None] <= 0)


def keep_main(a: np.ndarray, min_frac=0.0015, thr=0.5) -> np.ndarray:
    """Drop small floating specks (dust, model artefacts) but keep every reasonably sized piece."""
    m = (a > thr).astype(np.uint8)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(m, 8)
    if n <= 1:
        return a
    min_area = max(30, int(min_frac * a.size))
    keep = np.zeros(n, bool)
    keep[1:] = stats[1:, cv2.CC_STAT_AREA] >= min_area
    k = keep[lab].astype(np.uint8)
    k = cv2.dilate(k, np.ones((9, 9), np.uint8))          # keep soft fibres around kept pieces
    return a * k


def clean_haze(rgba: np.ndarray, lo=0.12, hi=0.9) -> np.ndarray:
    """Stretch alpha to kill faint haze (model-drawn shadows) while keeping fibre edges."""
    a = rgba[..., 3]
    a2 = np.clip((a - lo) / (hi - lo), 0, 1)
    return np.dstack([rgba[..., :3], keep_main(a2)])


def haze_ratio(rgba) -> float:
    a = rgba[..., 3]
    return float(((a > 0.04) & (a < 0.6)).mean())


# ---------------------------------------------------------------- anchors
def anchors(a: np.ndarray, thr=0.5) -> dict:
    m = a > thr
    ys, xs = np.nonzero(m)
    if len(ys) == 0:
        return {}
    y0, y1, x0, x1 = int(ys.min()), int(ys.max()), int(xs.min()), int(xs.max())
    h = y1 - y0 + 1
    low = m[max(y0, y1 - int(h * 0.12)):y1 + 1]
    lx = np.nonzero(low)[1]
    foot_x = float(np.median(lx)) if len(lx) else float((x0 + x1) / 2)
    return {"bbox": [x0, y0, x1, y1], "foot": [foot_x, float(y1)], "height": h, "width": x1 - x0 + 1,
            "center": [float(xs.mean()), float(ys.mean())]}


# ---------------------------------------------------------------- sheets
def slice_sheet(rgba: np.ndarray, rows: int, cols: int, n: int | None = None, mode="subject"):
    """Split a pose sheet into cells. mode='subject' assigns connected pieces to grid cells by centroid
    (robust to the model drifting off-grid); mode='grid' cuts at equal grid lines (fx sheets).
    Returns list of (rgba_crop, anchors) in reading order, plus warnings."""
    H, W = rgba.shape[:2]
    n = n or rows * cols
    a = rgba[..., 3]
    warns = []
    cw, ch = W / cols, H / rows
    if mode == "grid":
        cells = []
        for i in range(n):
            r, c = divmod(i, cols)
            crop = rgba[int(r * ch):int((r + 1) * ch), int(c * cw):int((c + 1) * cw)].copy()
            cells.append(crop)
    else:
        m = (a > 0.35).astype(np.uint8)
        k, lab, stats, cent = cv2.connectedComponentsWithStats(m, 8)
        masks = [np.zeros((H, W), np.float32) for _ in range(rows * cols)]
        big = stats[1:, cv2.CC_STAT_AREA].max() if k > 1 else 0
        for j in range(1, k):
            area = stats[j, cv2.CC_STAT_AREA]
            if area < big * 0.004:
                continue
            cx, cy = cent[j]
            idx = min(rows - 1, int(cy // ch)) * cols + min(cols - 1, int(cx // cw))
            masks[idx][lab == j] = 1
        cells = []
        for idx in range(n):
            mk = masks[idx]
            if mk.sum() == 0:
                warns.append(f"cell {idx}: empty")
                cells.append(None)
                continue
            mk = cv2.dilate(mk, np.ones((11, 11), np.uint8))
            crop = rgba.copy()
            crop[..., 3] = a * mk
            x0, y0, x1, y1 = bbox_of(crop[..., 3])
            crop = crop[y0:y1, x0:x1]
            cells.append(crop)
            r0, c0 = divmod(idx, cols)
            if x0 < c0 * cw - cw * 0.08 or x1 > (c0 + 1) * cw + cw * 0.08:
                warns.append(f"cell {idx}: subject crosses its column; check the slice")
        cells = [c for c in cells]
    out = []
    for c in cells:
        if c is None:
            out.append((None, {}))
            continue
        x0, y0, x1, y1 = bbox_of(c[..., 3])
        c = pad(c[y0:y1, x0:x1], 6)
        out.append((c, anchors(c[..., 3])))
    hs = [an["height"] for _, an in out if an]
    if hs and max(hs) / max(1, min(hs)) > 1.9 and mode == "subject":
        warns.append(f"cell heights vary {min(hs)}..{max(hs)} px; fine for crouch/jump, else regenerate")
    return out, warns


def bbox_of(a, thr=0.02):
    ys, xs = np.nonzero(a > thr)
    if len(ys) == 0:
        return 0, 0, a.shape[1], a.shape[0]
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1


def pad(c, p):
    return np.pad(c, ((p, p), (p, p), (0, 0)))


def normalize_cells(cells, neutral=0, ground_pad=8):
    """Put every cell on one canvas with the foot point at the same pixel, so swapping cells never jumps.
    Returns (canvases, meta). meta.anchor = foot pixel on the canvas, meta.ref_h = neutral cell height."""
    valid = [(c, an) for c, an in cells if c is not None]
    left = max(an["foot"][0] for _, an in valid)
    right = max(c.shape[1] - an["foot"][0] for c, an in valid)
    up = max(an["foot"][1] for _, an in valid)
    down = max(c.shape[0] - an["foot"][1] for c, an in valid)
    Wc, Hc = int(np.ceil(left + right)) + 4, int(np.ceil(up + max(down, ground_pad))) + 4
    ax, ay = int(np.ceil(left)) + 2, int(np.ceil(up)) + 2
    outs = []
    for c, an in cells:
        if c is None:
            outs.append(None)
            continue
        cv = np.zeros((Hc, Wc, 4), np.float32)
        ox, oy = int(round(ax - an["foot"][0])), int(round(ay - an["foot"][1]))
        cv[oy:oy + c.shape[0], ox:ox + c.shape[1]] = c
        outs.append(cv)
    ref = cells[neutral][1] if cells[neutral][0] is not None else valid[0][1]
    return outs, {"size": [Wc, Hc], "anchor": [ax, ay], "ref_h": ref["height"]}


def preview(cells, out, meta=None, cols=4, bg=(138, 138, 138)):
    cs = [c for c in cells if c is not None]
    if not cs:
        return
    w = max(c.shape[1] for c in cs)
    h = max(c.shape[0] for c in cs)
    rows = (len(cells) + cols - 1) // cols
    sheet = Image.new("RGB", (w * cols, h * rows), bg)
    d = ImageDraw.Draw(sheet)
    for i, c in enumerate(cells):
        r, k = divmod(i, cols)
        if c is None:
            d.text((k * w + 10, r * h + 10), f"{i} EMPTY", fill=(255, 0, 0))
            continue
        im = Image.fromarray((c * 255).astype(np.uint8), "RGBA")
        sheet.paste(im, (k * w, r * h), im)
        if meta:
            ax, ay = meta["anchor"]
            d.ellipse((k * w + ax - 5, r * h + ay - 5, k * w + ax + 5, r * h + ay + 5), outline=(255, 40, 40), width=2)
            d.line((k * w, r * h + ay, (k + 1) * w, r * h + ay), fill=(255, 80, 80))
        d.text((k * w + 6, r * h + 4), str(i), fill=(255, 255, 0))
    sheet.save(out)
