# A clay penguin waddles, belly-slides and catches a snowflake

Style **clay** · 6 s, 1 shot · 1080×1350

| | |
|---|---|
| Generated images | 5 (Nano Banana 2.1, 2K) |
| Rig masks | 2 (SAM 3) |
| Cut-outs | local ISNet matting, free |
| fal.ai spend | **$0.31** |

Waddle cycle with a body wobble, a belly slide that eases out, a happy hop, a flipper wave (rig + blink) and a snowflake on the beak. The first snowy set showed studio stands and was generated once more ($0.06, included in the spend).

`jobs.json` holds every prompt exactly as it was sent (the recipe), `scene.json` the full film. To remake it:

```bash
K="python3 plugin/skills/kukla/scripts/kukla.py"
$K init films/clay-penguin --style clay --size feed
cp examples/clay-penguin/jobs.json films/clay-penguin/jobs/jobs.json   # then set every "status" to "pending"
$K cost films/clay-penguin                                        # approve, then gen / ingest
```
Images differ on every generation, so positions in `scene.json` may need small adjustments.
