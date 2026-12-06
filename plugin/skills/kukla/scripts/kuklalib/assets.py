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


def _bg_surface(lab: np.ndarray, w=16) -> np.ndarray:
    """Studio backdrops are never perfectly flat: fit a smooth quadratic surface to the border (Lab)."""
    H, W = lab.shape[:2]
    m = np.zeros((H, W), bool)
    m[:w], m[-w:], m[:, :w], m[:, -w:] = True, True, True, True
    ys, xs = np.nonzero(m)
    step = max(1, len(ys) // 6000)
    ys, xs = ys[::step], xs[::step]
    X = np.column_stack([np.ones_like(xs), xs / W, ys / H, (xs / W) ** 2, (ys / H) ** 2, xs * ys / (W * H)]).astype(np.float32)
    gy, gx = np.mgrid[0:H, 0:W]
    G = np.stack([np.ones_like(gx), gx / W, gy / H, (gx / W) ** 2, (gy / H) ** 2, gx * gy / (W * H)], -1).astype(np.float32)
    out = np.empty_like(lab)
    resid = []
    for c in range(3):
        coef, *_ = np.linalg.lstsq(X, lab[ys, xs, c], rcond=None)
        out[..., c] = G @ coef
        resid.append(np.abs(X @ coef - lab[ys, xs, c]))
    return out, float(np.percentile(np.max(resid, axis=0), 90))


def key_flat(rgba: np.ndarray, lo=None, hi=None):
    """Soft key against a studio backdrop. Returns (rgba_out, quality 0..1).
    Only background CONNECTED TO THE IMAGE BORDER is removed, so pale areas inside the puppet
    (a cream belly, a white muzzle) stay opaque even when they match the backdrop colour.
    Soft contact shadows (darker, same chroma) go with the background."""
    rgb = rgba[..., :3]
    lab = cv2.cvtColor((rgb * 255).astype(np.uint8), cv2.COLOR_RGB2LAB).astype(np.float32)
    bg_lab, spread = _bg_surface(lab)
    dl = lab[..., 0] - bg_lab[..., 0]
    dc = np.sqrt((lab[..., 1] - bg_lab[..., 1]) ** 2 + (lab[..., 2] - bg_lab[..., 2]) ** 2)
    # darker-than-backdrop with little chroma change is a shadow: weigh lightness less there
    wl = np.where((dl < 0) & (dl > -38) & (dc < 6), 0.22, 0.6)
    d = np.sqrt((dl * wl) ** 2 + dc ** 2)
    lo = lo if lo is not None else max(5.0, spread * 0.8 + 4)
    hi = hi if hi is not None else lo + 14
    a = np.clip((d - lo) / (hi - lo), 0, 1)
    # enclosed "background-like" regions are part of the subject
    bgc = (a < 0.5).astype(np.uint8)
    n, lab_, st, _ = cv2.connectedComponentsWithStats(bgc, 4)
    H, W = a.shape
    border = set(np.unique(np.concatenate([lab_[0], lab_[-1], lab_[:, 0], lab_[:, -1]]))) - {0}
    inner = (bgc > 0) & ~np.isin(lab_, list(border))
    inner = cv2.morphologyEx(inner.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)) > 0
    a[inner] = 1.0
    a = keep_main(a)
    a = cv2.GaussianBlur(a, (0, 0), 0.6)
    bg_rgb = cv2.cvtColor(np.clip(bg_lab, 0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB).astype(np.float32) / 255
    out = despill(rgb, a, bg_rgb)
    quality = float(np.clip(1 - spread / 18, 0, 1))
    return np.dstack([out, a]), quality


def despill(rgb, a, bg):
    """Remove background colour bleeding into semi-transparent edge pixels (un-premultiply against bg)."""
    bg = bg if np.ndim(bg) == 3 else np.broadcast_to(bg, rgb.shape)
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


# ---------------------------------------------------------------- semantic matting (local, free)
_SESSION = None


def _rembg():
    global _SESSION
    if _SESSION is None:
        from rembg import new_session                      # pip install "rembg[cpu]"; model ~170 MB, downloaded once
        _SESSION = new_session("isnet-general-use")
    return _SESSION


def matte(rgba: np.ndarray, method: str = "auto"):
    """Cut a puppet out of its studio backdrop. Returns (rgba, how).
    auto: local ISNet matting (semantic: keeps pale bellies, drops contact shadows, keeps fibres),
          falling back to the colour key when rembg is not installed."""
    if has_alpha(rgba):
        return clean_haze(rgba), "existing alpha"
    import os
    method = os.environ.get("KUKLA_MATTE", method)          # CI / offline: KUKLA_MATTE=key
    if method in ("auto", "isnet"):
        try:
            from rembg import remove
            im = Image.fromarray((rgba[..., :3] * 255).astype(np.uint8), "RGB")
            a = np.asarray(remove(im, session=_rembg(), only_mask=True)).astype(np.float32) / 255
            a = keep_main(a, thr=0.4)
            # ISNet can miss dark, low-contrast parts (a charcoal clay body on grey). If the colour key finds a much
            # bigger subject, take the union so the puppet is never cut in half.
            ko, kq = key_flat(rgba)
            if kq > 0.5 and (a > 0.5).sum() < 0.6 * (ko[..., 3] > 0.5).sum():
                a = keep_main(np.maximum(a, ko[..., 3]), thr=0.4)
            lab = cv2.cvtColor((rgba[..., :3] * 255).astype(np.uint8), cv2.COLOR_RGB2LAB).astype(np.float32)
            bg_lab, _ = _bg_surface(lab)
            bg_rgb = cv2.cvtColor(np.clip(bg_lab, 0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB).astype(np.float32) / 255
            return np.dstack([despill(rgba[..., :3], a, bg_rgb), a]), "isnet matting (local)"
        except ImportError:
            if method == "isnet":
                raise SystemExit('rembg is not installed: pip install "rembg[cpu]"')
    out, q = key_flat(rgba)
    return out, f"colour key (backdrop uniformity {q:.2f})"


def matte_sheet(rgba: np.ndarray, rows: int, cols: int, method="auto"):
    """Matte a pose sheet cell by cell (each cell gets the model's full resolution)."""
    if has_alpha(rgba):
        return clean_haze(rgba), "existing alpha"
    H, W = rgba.shape[:2]
    ch, cw = H / rows, W / cols
    alpha = np.zeros((H, W), np.float32)
    rgb = rgba[..., :3].copy()
    how = ""
    for r in range(rows):
        for c in range(cols):
            m = 0.04
            y0, y1 = int(max(0, (r - m) * ch)), int(min(H, (r + 1 + m) * ch))
            x0, x1 = int(max(0, (c - m) * cw)), int(min(W, (c + 1 + m) * cw))
            cut, how = matte(rgba[y0:y1, x0:x1], method)
            alpha[y0:y1, x0:x1] = np.maximum(alpha[y0:y1, x0:x1], cut[..., 3])
            sel = cut[..., 3] > 0.02
            rgb[y0:y1, x0:x1][sel] = cut[..., :3][sel]
    return np.dstack([rgb, alpha]), how + " per cell"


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
