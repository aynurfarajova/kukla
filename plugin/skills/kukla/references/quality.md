# Checks before delivery

Run `kukla.py lint`, render stills at the key beats, a half-size preview, then `kukla.py review`. Look at every image it
writes. Each item is pass / fixed / known issue / not checked; what you did not look at is "not checked", never "pass".

| Check | How | Pass |
|---|---|---|
| Lint | `kukla.py lint` | no ERROR; every WARN fixed or explained |
| Character identity | slice previews + contact sheet | same colours, proportions and costume in every cell and shot |
| Grounding | stills at landings and walks | feet on the ground point, contact shadow touching, no floating |
| Swaps | consecutive stills around each cell change | no jump in position or scale |
| Rig | stills at the widest rotation | joint looks natural, no hole, no ghost outline |
| Life | `review.json` longest_still_s | < 2 s (end card excluded) |
| Cuts | `out/cuts.jpg` | wipe covers the cut fully, no flash frame, new shot reads instantly |
| Safe zone | `out/safe_zone.jpg` | captions and faces outside the red strips (portrait) |
| Text | stills with captions | spelling, line breaks, readable size, on screen ≥ 1.2 s per line |
| End card | last still | logo + motto present, light background |
| Sound | `kukla.py sound <film> --check` on the delivered file | ≈ -14 LUFS, true peak ≤ -1 dBTP; "listening: not listened by the agent" |
| Spend | `kukla.py cost` (ledger line) | within the film budget |
