"""Offline test assets drawn in code, so the whole pipeline (key, slice, rig, scene, render) can be proven
before any fal credits are spent. They look like rough felt, not like a finished film."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

GREY = (138, 138, 138)


def fuzz(im: Image.Image, seed=0) -> Image.Image:
    rng = np.random.default_rng(seed)
    a = np.asarray(im).astype(np.float32)
    n = rng.normal(0, 9, a.shape[:2])[..., None]
    a[..., :3] += n
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), im.mode)


def bunny(arm_l=0, arm_r=0, ear_l=0, ear_r=0, crouch=0.0, eyes=True, size=600, masks=False):
    """Draw a felt bunny on grey. Returns image (and part masks when masks=True)."""
    W = H = size
    im = Image.new("RGB", (W, H), GREY)
    layers = {k: Image.new("L", (W, H), 0) for k in ("ear_l", "ear_r", "arm_l", "arm_r")}
    d = ImageDraw.Draw(im)
    cx, foot = W // 2, int(H * 0.9)
    bh = int(H * 0.36 * (1 - crouch * 0.25))
    body = (cx - int(W * 0.16), foot - bh, cx + int(W * 0.16), foot)
    head_c = (cx, body[1] - int(H * 0.08))
    hr = int(W * 0.14)

    def ear(side, ang, key):
        e = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ed = ImageDraw.Draw(e)
        ex = head_c[0] + side * int(hr * 0.45)
        box = (ex - int(W * 0.045), head_c[1] - hr - int(H * 0.2), ex + int(W * 0.045), head_c[1] - int(hr * 0.5))
        ed.ellipse(box, fill=(246, 244, 240, 255))
        ed.ellipse((box[0] + 12, box[1] + 18, box[2] - 12, box[3] - 22), fill=(240, 186, 190, 255))
        e = e.rotate(ang, center=(ex, head_c[1] - int(hr * 0.7)), resample=Image.BICUBIC)
        im.paste(e, (0, 0), e)
        layers[key].paste(e.split()[3])

    ear(-1, ear_l, "ear_l")
    ear(1, ear_r, "ear_r")
    d.ellipse(body, fill=(244, 242, 238))
    d.ellipse((head_c[0] - hr, head_c[1] - hr, head_c[0] + hr, head_c[1] + hr), fill=(246, 244, 240))
    # scarf
    d.rounded_rectangle((cx - int(W * 0.15), body[1] + 4, cx + int(W * 0.15), body[1] + 34), 14, fill=(196, 64, 58))
    d.rounded_rectangle((cx + int(W * 0.04), body[1] + 20, cx + int(W * 0.1), body[1] + 110), 10, fill=(186, 58, 52))
    if eyes:
        for s in (-1, 1):
            d.ellipse((head_c[0] + s * 34 - 9, head_c[1] - 8, head_c[0] + s * 34 + 9, head_c[1] + 12), fill=(30, 26, 30))
    else:
        for s in (-1, 1):
            d.arc((head_c[0] + s * 34 - 11, head_c[1] - 4, head_c[0] + s * 34 + 11, head_c[1] + 12), 200, 340, fill=(30, 26, 30), width=4)
    for s in (-1, 1):
        d.ellipse((head_c[0] + s * 58 - 14, head_c[1] + 16, head_c[0] + s * 58 + 14, head_c[1] + 30), fill=(242, 190, 192))
    d.ellipse((head_c[0] - 7, head_c[1] + 14, head_c[0] + 7, head_c[1] + 24), fill=(214, 120, 128))

    def arm(side, ang, key):
        e = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ed = ImageDraw.Draw(e)
        sx = cx + side * int(W * 0.13)
        sy = body[1] + int(bh * 0.25)
        ed.ellipse((sx - 26, sy - 14, sx + 26, sy + int(bh * 0.5)), fill=(240, 238, 233, 255))
        e = e.rotate(ang * side, center=(sx, sy), resample=Image.BICUBIC)
        im.paste(e, (0, 0), e)
        layers[key].paste(e.split()[3])

    arm(-1, arm_l, "arm_l")
    arm(1, arm_r, "arm_r")
    for s in (-1, 1):
        d.ellipse((cx + s * 60 - 34, foot - 24, cx + s * 60 + 34, foot + 6), fill=(236, 234, 228))
    head = Image.new("L", (W, H), 0)
    ImageDraw.Draw(head).ellipse((head_c[0] - hr, head_c[1] - hr, head_c[0] + hr, head_c[1] + hr), fill=255)
    for k in ("ear_l", "ear_r"):
        layers[k] = Image.fromarray((np.asarray(layers[k]) * (np.asarray(head) < 128)).astype(np.uint8))
    im = fuzz(im.filter(ImageFilter.GaussianBlur(0.8)), seed=abs(arm_l + 7 * ear_l + 1000))
    return (im, layers) if masks else im


def make(film: Path):
    raw = film / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    base, layers = bunny(masks=True)
    base.save(raw / "char_bunny.png")
    for k, m in layers.items():
        m.save(raw / f"mask_{k}.png")
    bunny(eyes=False).save(raw / "char_bunny_blink.png")
    poses = [dict(), dict(arm_r=-60), dict(arm_r=-120, ear_r=10), dict(arm_l=40, arm_r=40, crouch=0.6, ear_l=-25, ear_r=25),
             dict(arm_l=-20, arm_r=-20, ear_l=10, ear_r=-10), dict(ear_l=-30, ear_r=30), dict(arm_l=-150, arm_r=-150), dict(crouch=0.3, arm_r=20)]
    sheet = Image.new("RGB", (2400, 1200), GREY)
    for i, kw in enumerate(poses):
        r, c = divmod(i, 4)
        sheet.paste(bunny(**kw), (c * 600, r * 600))
    sheet.save(raw / "sheet_bunny_act.png")
    # night background
    W, H = 1920, 1080
    y = np.linspace(0, 1, H)[:, None, None]
    sky = (np.array([18, 28, 70]) * (1 - y) + np.array([60, 80, 140]) * y)
    bg = np.repeat(sky, W, axis=1).astype(np.uint8)
    im = Image.fromarray(bg, "RGB")
    d = ImageDraw.Draw(im)
    rng = np.random.default_rng(3)
    for i in range(14):
        x = int(rng.uniform(0, W)); h = int(rng.uniform(220, 420)); base_y = int(H * 0.72)
        d.polygon([(x, base_y - h), (x - h // 3, base_y), (x + h // 3, base_y)], fill=(24, 58, 60))
        d.polygon([(x, base_y - h), (x - h // 6, base_y - h // 2), (x + h // 6, base_y - h // 2)], fill=(222, 230, 245))
    d.rectangle((0, int(H * 0.7), W, H), fill=(196, 208, 236))
    d.ellipse((-200, int(H * 0.62), W + 200, H + 300), fill=(214, 224, 246))
    d.rectangle((1500, 560, 1516, 800), fill=(70, 50, 36)); d.ellipse((1480, 530, 1536, 586), fill=(255, 196, 110))
    im = fuzz(im.filter(ImageFilter.GaussianBlur(1.6)), 5)
    im.save(raw / "bg_forest.png")
    im2 = Image.fromarray(np.repeat((np.array([12, 20, 52]) * (1 - y) + np.array([40, 56, 110]) * y), W, axis=1).astype(np.uint8))
    d2 = ImageDraw.Draw(im2)
    d2.rectangle((0, int(H * 0.74), W, H), fill=(182, 196, 228))
    for x in range(200, W, 380):
        d2.rectangle((x, int(H * 0.62), x + 24, int(H * 0.78)), fill=(74, 56, 44))
    fuzz(im2.filter(ImageFilter.GaussianBlur(1.6)), 6).save(raw / "bg_field.png")
    # wool texture
    n = rng.random((H // 8, W // 8))
    tex = Image.fromarray((n * 60 + 190).astype(np.uint8)).resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(6)).convert("RGB")
    fuzz(tex, 9).save(raw / "tex_wool.png")
    print(f"placeholder assets in {raw}")
