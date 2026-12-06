# Fənər — a felt bunny brings a lantern to a cold squirrel

Style **felt** · 17.6 s · 1080×1920 · 3 shots + end card

| | |
|---|---|
| Generated images | 9 (Nano Banana 2.1, 2K) |
| Rig masks | 4 (SAM 3) |
| Cut-outs | local ISNet matting, free |
| fal.ai spend | **$0.56** |

`jobs.json` holds every prompt exactly as it was sent (the recipe), `scene.json` the full film. To remake it:

```bash
K="python3 plugin/skills/kukla/scripts/kukla.py"
$K init films/fener-felt-lantern --style felt --size portrait
cp examples/fener-felt-lantern/jobs.json films/fener-felt-lantern/jobs/jobs.json   # then set every "status" to "pending"
$K cost films/fener-felt-lantern                                        # approve, then gen / ingest
```
Images differ on every generation, so positions in `scene.json` may need small adjustments.

`scene_4x5.json` is the same film re-framed to 4:5 for LinkedIn from the same images (`focus` on the sets, remapped `y`/`h`): no new image, $0.00.
