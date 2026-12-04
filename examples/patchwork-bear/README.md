# A stitched patchwork bear waves hello

Style **patchwork** · 2.5 s · 1080×1350

| | |
|---|---|
| Generated images | 3 (Nano Banana 2.1, 2K) |
| Rig masks | 3 (SAM 3) |
| Cut-outs | local ISNet matting, free |
| fal.ai spend | **$0.19** |

`jobs.json` holds every prompt exactly as it was sent (the recipe), `scene.json` the full film. To remake it:

```bash
K="python3 plugin/skills/kukla/scripts/kukla.py"
$K init films/patchwork-bear --style patchwork --size feed
cp examples/patchwork-bear/jobs.json films/patchwork-bear/jobs/jobs.json   # then set every "status" to "pending"
$K cost films/patchwork-bear                                        # approve, then gen / ingest
```
Images differ on every generation, so positions in `scene.json` may need small adjustments.
