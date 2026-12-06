# A paper fox pops up, leaves home and walks into the forest

Style **papercraft** · 8.6 s, 3 shots · 1080×1350

| | |
|---|---|
| Generated images | 7 (Nano Banana 2.1, 2K) |
| Rig masks | 3 (SAM 3) |
| Cut-outs | local ISNet matting, free |
| fal.ai spend | **$0.41** |

Shot 1 is the original pop-up (rig: ears, tail, blink). Shots 2-3 were added later from **three** new images only (cottage, forest, a 6-pose walk sheet made with the first fox as reference): the walk is a 4-cell cycle on twos, the fox grows as it comes down the path, then sniffs the air and sits.

`jobs.json` holds every prompt exactly as it was sent (the recipe), `scene.json` the full film. To remake it:

```bash
K="python3 plugin/skills/kukla/scripts/kukla.py"
$K init films/papercraft-fox --style papercraft --size feed
cp examples/papercraft-fox/jobs.json films/papercraft-fox/jobs/jobs.json   # then set every "status" to "pending"
$K cost films/papercraft-fox                                        # approve, then gen / ingest
```
Images differ on every generation, so positions in `scene.json` may need small adjustments.
