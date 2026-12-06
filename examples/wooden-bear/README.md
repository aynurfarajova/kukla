# A wooden toy bear wakes up on the workbench

Style **wooden** · 6 s, 1 shot · 1080×1350

| | |
|---|---|
| Generated images | 4 (Nano Banana 2.1, 2K) |
| Rig masks | 3 (SAM 3) |
| Cut-outs | local ISNet matting, free |
| fal.ai spend | **$0.26** |

Sit → stretch → wave (rig: arm, ear, blink) → hop with squash on landing → bow. Dust motes float in the window light. The rig and the pose cells swap inside one shot with `show` windows.

`jobs.json` holds every prompt exactly as it was sent (the recipe), `scene.json` the full film. To remake it:

```bash
K="python3 plugin/skills/kukla/scripts/kukla.py"
$K init films/wooden-bear --style wooden --size feed
cp examples/wooden-bear/jobs.json films/wooden-bear/jobs/jobs.json   # then set every "status" to "pending"
$K cost films/wooden-bear                                        # approve, then gen / ingest
```
Images differ on every generation, so positions in `scene.json` may need small adjustments.
