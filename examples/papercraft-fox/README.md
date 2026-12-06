# A paper fox pops up, leaves home and walks into the forest

Style **papercraft** · 9 s, 3 shots · 1080×1350

| | |
|---|---|
| Generated images | 8 (Nano Banana 2.1, 2K) |
| Rig masks | 3 (SAM 3) |
| Cut-outs | local ISNet matting, free |
| fal.ai spend | **$0.48** |

Shot 1 is the original pop-up (rig: ears, tail, blink); the fox rises from the page, it is never scaled. Shots 2-3 came
later: a cottage, a forest and an 8-pose walk sheet (contact, down, passing, up, twice) sliced with `--anchor body`,
cycled at 8 fps so only the legs move. A first 6-pose sheet (kept for the sniff and sit poses) had too little leg
motion for a walk.

`jobs.json` holds every prompt exactly as it was sent (the recipe), `scene.json` the full film. To remake it:

```bash
K="python3 plugin/skills/kukla/scripts/kukla.py"
$K init films/papercraft-fox --style papercraft --size feed
cp examples/papercraft-fox/jobs.json films/papercraft-fox/jobs/jobs.json   # then set every "status" to "pending"
$K cost films/papercraft-fox                                        # approve, then gen / ingest
```
Images differ on every generation, so positions in `scene.json` may need small adjustments.
