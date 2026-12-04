"""fal.ai jobs: plan -> cost -> approve -> run (REST with FAL_KEY) or export/ingest (fal MCP).

Nothing is ever spent without an approval token that matches the exact pending job list.
The token is a short hash of the jobs file, so any edit to a job invalidates an earlier OK.
"""
from __future__ import annotations

import base64
import hashlib
import io
import json
import mimetypes
import os
import time
import urllib.request
from dataclasses import dataclass, field, asdict
from pathlib import Path

# Rates checked 2026-12-02 on fal (USD). Token-priced models use a measured per-image figure
# (fal.ai/nano-banana-2.1, default thinking, short prompt). Refresh with `kukla.py models --refresh`
# when the fal MCP or API is available; extra references and long prompts cost more.
MODELS = {
    "image":     {"endpoint": "google/nano-banana-2.1",       "per": {"1K": 0.0396, "2K": 0.0593, "4K": 0.1335}},
    "edit":      {"endpoint": "google/nano-banana-2.1/edit",  "per": {"1K": 0.0415, "2K": 0.0613, "4K": 0.1354}},
    "image_alt": {"endpoint": "fal-ai/nano-banana-2",         "per": {"any": 0.08}},
    "edit_pro":  {"endpoint": "fal-ai/nano-banana-pro/edit",  "per": {"any": 0.15}},
    "cutout":    {"endpoint": "fal-ai/birefnet/v2",           "per": {"any": 0.002}},
    "segment":   {"endpoint": "fal-ai/sam-3/image",           "per": {"any": 0.005}},
    "depth":     {"endpoint": "fal-ai/image-preprocessors/depth-anything/v2", "per": {"any": 0.005}},
}
REF_EXTRA = 0.002          # rough cost per extra reference image on token-priced models
SAFETY = 1.15              # estimates are shown with a 15% margin


@dataclass
class Job:
    id: str
    kind: str                      # character | sheet | parts | background | prop | fx | texture | variant | cutout | segment | depth
    model: str                     # key in MODELS
    prompt: str = ""
    refs: list[str] = field(default_factory=list)      # local paths (relative to film)
    params: dict = field(default_factory=dict)
    out: str = ""                  # raw/<id>.png
    meta: dict = field(default_factory=dict)            # grid, neutral cell, part names ...
    status: str = "pending"        # pending | done | failed
    result_url: str = ""
    cost: float = 0.0

    def estimate(self) -> float:
        m = MODELS[self.model]
        res = self.params.get("resolution", "1K")
        per = m["per"].get(res, m["per"].get("any", max(m["per"].values())))
        n = int(self.params.get("num_images", 1))
        extra = REF_EXTRA * max(0, len(self.refs) - 1) if self.model.startswith("edit") else 0
        return round((per + extra) * n, 4)


class Queue:
    def __init__(self, film: Path):
        self.film = Path(film)
        self.path = self.film / "jobs" / "jobs.json"
        self.ledger = self.film / "jobs" / "ledger.json"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.jobs: list[Job] = []
        if self.path.exists():
            self.jobs = [Job(**j) for j in json.loads(self.path.read_text())]

    # ---------- bookkeeping
    def save(self):
        self.path.write_text(json.dumps([asdict(j) for j in self.jobs], indent=2, ensure_ascii=False))

    def add(self, job: Job, replace=False) -> Job:
        job.out = job.out or f"raw/{job.id}.png"
        for i, j in enumerate(self.jobs):
            if j.id == job.id:
                if j.status == "done" and not replace:
                    raise ValueError(f"job {job.id} already done; pass --replace to redo it (keeps the old image as _bad)")
                if j.status == "done":
                    old = self.film / j.out
                    if old.exists():
                        old.rename(old.with_name(old.stem + f"_bad{int(time.time())}" + old.suffix))
                self.jobs[i] = job
                self.save()
                return job
        self.jobs.append(job)
        self.save()
        return job

    def get(self, jid: str) -> Job:
        for j in self.jobs:
            if j.id == jid:
                return j
        raise KeyError(jid)

    def pending(self) -> list[Job]:
        return [j for j in self.jobs if j.status != "done"]

    def ready(self) -> list[Job]:
        """Pending jobs whose reference images already exist (dependencies resolved)."""
        return [j for j in self.pending() if all((self.film / r).exists() for r in j.refs)]

    # ---------- cost gate
    def token(self, jobs=None) -> str:
        jobs = self.pending() if jobs is None else jobs
        blob = json.dumps([[j.id, j.model, j.prompt, j.refs, j.params] for j in jobs], sort_keys=True)
        return hashlib.sha256(blob.encode()).hexdigest()[:8]

    def cost_table(self, jobs=None) -> tuple[str, float]:
        jobs = self.pending() if jobs is None else jobs
        rows, total = [], 0.0
        for j in jobs:
            c = j.estimate()
            total += c
            rows.append(f"  {j.id:<28} {j.kind:<11} {MODELS[j.model]['endpoint']:<44} ${c:.4f}")
        spent = self.spent()
        txt = "\n".join(rows) + (
            f"\n  {'-'*90}\n  estimate ${total:.2f}  (with {round((SAFETY - 1) * 100)}% margin: ${total*SAFETY:.2f})"
            f"   already spent in this film: ${spent:.2f}\n  approval token: {self.token(jobs)}")
        return txt, total * SAFETY

    def spent(self) -> float:
        if not self.ledger.exists():
            return 0.0
        return round(sum(e["cost"] for e in json.loads(self.ledger.read_text())), 4)

    def _log(self, job: Job):
        led = json.loads(self.ledger.read_text()) if self.ledger.exists() else []
        led.append({"id": job.id, "model": MODELS[job.model]["endpoint"], "cost": job.cost, "at": time.strftime("%F %T")})
        self.ledger.write_text(json.dumps(led, indent=2))

    def check_token(self, token: str, jobs=None):
        if token != self.token(jobs):
            raise SystemExit("approval token does not match the current pending jobs: run `kukla.py cost` again "
                             "and show the new estimate to the user before generating.")

    # ---------- MCP path: export payloads, ingest results
    def payload(self, job: Job, ref_urls: list[str] | None = None) -> dict:
        ep = MODELS[job.model]["endpoint"]
        inp = dict(job.params)
        if job.model in ("cutout", "segment", "depth"):
            inp["image_url"] = (ref_urls or [""])[0]
        else:
            inp["prompt"] = job.prompt
            if job.model.startswith("edit"):
                inp["image_urls"] = ref_urls or []
        return {"endpoint_id": ep, "input": inp}

    def ingest(self, jid: str, url: str, cost: float | None = None):
        job = self.get(jid)
        job.out = job.out or f"raw/{job.id}.png"
        out = self.film / job.out
        out.parent.mkdir(parents=True, exist_ok=True)
        if url.startswith("data:"):
            out.write_bytes(base64.b64decode(url.split(",", 1)[1]))
        else:
            with urllib.request.urlopen(url, timeout=120) as r:
                out.write_bytes(r.read())
        job.status, job.result_url = "done", url
        job.cost = job.estimate() if cost is None else cost
        self._log(job)
        self.save()
        return out

    # ---------- REST path (FAL_KEY), used when Claude Code runs locally
    def run(self, token: str, only: list[str] | None = None, poll=3.0, timeout=900):
        key = os.environ.get("FAL_KEY")
        if not key:
            raise SystemExit("FAL_KEY is not set. Either export FAL_KEY (fal.ai dashboard -> Keys) or run the jobs "
                             "through the fal MCP: `kukla.py jobs <film> --export`, then `kukla.py ingest`.")
        approved = [j for j in self.pending() if not only or j.id in only]
        self.check_token(token, approved)
        hdr = {"Authorization": f"Key {key}", "Content-Type": "application/json"}
        done = []
        ids = {j.id for j in approved}
        while True:      # dependency waves: a job runs once its reference images exist
            wave = [j for j in self.ready() if j.id in ids and j.id not in done]
            if not wave:
                break
            for job in wave:
                self._run_one(job, hdr, poll, timeout)
                done.append(job.id)
        left = ids - set(done)
        if left:
            print(f"not run (missing references): {', '.join(sorted(left))}")
        return done

    def _run_one(self, job: Job, hdr: dict, poll: float, timeout: int):
        refs = [data_uri(self.film / r) for r in job.refs]
        p = self.payload(job, refs)
        req = urllib.request.Request(f"https://queue.fal.run/{p['endpoint_id']}", data=json.dumps(p["input"]).encode(),
                                     headers=hdr, method="POST")
        sub = json.loads(urllib.request.urlopen(req, timeout=60).read())
        t0 = time.time()
        while True:
            st = json.loads(urllib.request.urlopen(urllib.request.Request(sub["status_url"], headers=hdr), timeout=60).read())
            if st.get("status") == "COMPLETED":
                break
            if time.time() - t0 > timeout:
                raise SystemExit(f"{job.id}: still running after {timeout}s; request {sub['request_id']} (not resubmitted)")
            time.sleep(poll)
        res = json.loads(urllib.request.urlopen(urllib.request.Request(sub["response_url"], headers=hdr), timeout=60).read())
        url = first_media_url(res)
        if not url:
            job.status = "failed"
            self.save()
            raise SystemExit(f"{job.id}: no image in result: {json.dumps(res)[:400]}")
        self.ingest(job.id, url)
        if job.model == "segment":
            save_masks(self.film / job.out, res)
        print(f"done {job.id} -> {job.out}")


def first_media_url(res: dict) -> str:
    for k in ("images", "masks"):
        if res.get(k):
            return res[k][0]["url"]
    for k in ("image", "mask_image"):
        if isinstance(res.get(k), dict) and res[k].get("url"):
            return res[k]["url"]
    return ""


def save_masks(out: Path, res: dict):
    """SAM returns several masks; keep all of them next to the first one."""
    for i, m in enumerate(res.get("masks", [])[1:], start=1):
        with urllib.request.urlopen(m["url"], timeout=120) as r:
            out.with_name(f"{out.stem}_{i}{out.suffix}").write_bytes(r.read())


def data_uri(p: Path, max_side=1536) -> str:
    from PIL import Image
    im = Image.open(p)
    if max(im.size) > max_side:
        im.thumbnail((max_side, max_side))
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()
