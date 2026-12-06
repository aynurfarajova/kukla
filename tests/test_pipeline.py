"""Offline pipeline tests: placeholder puppets -> cut-out -> slice -> rig -> overlay -> scene lint.
No network, no fal credits. Run: pytest -q"""
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "plugin/skills/kukla/scripts"
sys.path.insert(0, str(SCRIPTS))
os.environ["KUKLA_MATTE"] = "key"

from kuklalib import assets as A  # noqa: E402
from kuklalib import rig as R  # noqa: E402
from kuklalib import prompts as P  # noqa: E402
from kuklalib.fal import Job, Queue  # noqa: E402

K = [sys.executable, str(SCRIPTS / "kukla.py")]


def run(*args, cwd=None):
    p = subprocess.run([*K, *map(str, args)], cwd=cwd, capture_output=True, text=True, env={**os.environ})
    assert p.returncode == 0, p.stdout + p.stderr
    return p.stdout


@pytest.fixture(scope="module")
def film(tmp_path_factory):
    f = tmp_path_factory.mktemp("films") / "demo"
    run("init", f, "--style", "felt", "--size", "landscape", "--dur", "6")
    run("placeholder", f)
    return f


def test_styles_fill_every_template():
    for st in P.styles():
        for kind in st["templates"]:
            txt = P.fill(st, kind, subject="a fox", scene="a meadow", stage="lower", light="day", view="closer",
                         change="eyes closed", n=4, rows=2, cols=2, poses="(1) a; (2) b", aspect="16:9")
            assert "{" not in txt and len(txt) > 60


def test_cost_gate_token_changes_with_prompt(film):
    q = Queue(film)
    q.add(Job(id="c1", kind="character", model="image", prompt="a", params={"resolution": "2K"}))
    t1 = q.token()
    q.add(Job(id="c1", kind="character", model="image", prompt="b", params={"resolution": "2K"}))
    assert q.token() != t1
    txt, total = q.cost_table()
    assert "approval token" in txt and total > 0.05


def test_key_keeps_enclosed_regions():
    img = np.full((200, 200, 4), [0.54, 0.54, 0.54, 1.0], np.float32)
    img[40:160, 40:160, :3] = [0.8, 0.3, 0.2]                  # puppet
    img[80:120, 80:120, :3] = [0.55, 0.55, 0.55]               # backdrop-coloured belly inside it
    out, _ = A.key_flat(img)
    assert out[100, 100, 3] > 0.9 and out[5, 5, 3] < 0.1


def test_slice_aligns_feet(film):
    run("slice", film, film / "raw/sheet_bunny_act.png", "--name", "act", "--rows", "2", "--cols", "4")
    cat = json.loads((film / "assets/catalog.json").read_text())["act"]
    ax, ay = cat["anchor"]
    for c in cat["cells"]:
        a = A.load_rgba(film / cat["dir"] / c)[..., 3]
        foot_y = np.nonzero(a.max(axis=1) > 0.5)[0].max()
        assert abs(foot_y - ay) <= 3


def test_rig_and_overlay(film):
    raw = film / "raw"
    run("rig", film, raw / "char_bunny.png", "--name", "bunny",
        *sum([["--part", f"{p}={raw}/mask_{p}.png"] for p in ("ear_l", "ear_r", "arm_l", "arm_r")], []))
    run("overlay", film, "--rig", "bunny", "--name", "blink", "--variant", raw / "char_bunny_blink.png")
    cat = json.loads((film / "assets/catalog.json").read_text())["bunny"]
    assert {p["id"] for p in cat["parts"]} == {"ear_l", "ear_r", "arm_l", "arm_r"}
    assert "blink" in cat["overlays"]
    body = A.load_rgba(film / cat["dir"] / "body.png")
    assert body[..., 3].mean() > 0.05


def test_scene_lint_clean(film):
    run("bg", film, film / "raw/bg_forest.png", "--name", "forest")
    run("catalog", film)
    sc = json.loads((film / "scene.json").read_text())
    sc["shots"] = [{"id": "s1", "dur": 3, "layers": [
        {"kind": "bg", "asset": "forest", "depth": 0},
        {"kind": "actor", "asset": "bunny", "x": 0.5, "y": 0.9, "h": 0.6, "idle": {"breathe": 0.01},
         "rig": {"ear_l": {"wave": [4, 0.4, 0]}}, "overlays": {"blink": {"times": [1.2], "dur": 0.12}}}]}]
    (film / "scene.json").write_text(json.dumps(sc))
    out = run("lint", film)
    assert "ERROR" not in out


def test_turntable_from_sheet_and_pair(film):
    raw = film / "raw"
    run("turntable", film, "--name", "tt8", "--sheet", raw / "sheet_bunny_act.png", "--order", "0,1,2,3,4,5,2m,1m")
    cat = json.loads((film / "assets/catalog.json").read_text())["tt8"]
    assert cat["type"] == "turntable" and len(cat["views"]) == 8
    assert cat["views"][6] == {"img": "02.png", "mirror": True}
    sizes = {A.load_rgba(film / cat["dir"] / f"{i:02d}.png").shape for i in range(8)}
    assert len(sizes) == 1                                       # one canvas: the puppet never jumps while turning
    run("turntable", film, "--name", "tt2", "--front", raw / "char_bunny.png", "--back", raw / "char_bunny_blink.png")
    assert len(json.loads((film / "assets/catalog.json").read_text())["tt2"]["views"]) == 2


def test_back_template_in_every_style():
    for st in P.styles():
        assert {"back", "turnaround"} <= set(st["templates"]) and "{view}" in st["templates"]["character"]
