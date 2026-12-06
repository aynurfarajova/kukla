# Changelog

## 0.2.0 (2026-12-06)

- New style pack: **wooden** (hand-carved toy puppets, ball joints on pegs, painted details, workshop light preset).
- **Turntables:** `kukla.py turntable` turns a front and a back photo into a puppet that spins on a little platform
  (`turntable` layer). Quarter mode gets four views from a 3/4 pair by mirroring. New prompt kind `back` in every style.
- Character prompts take a `--view` (straight front for turntable characters; 3/4 stays the default).
- Promo layers: `backdrop` (dark gradient, drifting grid, light bloom) and `video` (a finished film in a framed panel).
- Text layers: `weight`, `glow`, `out`, and `chip` pills for stat lines.
- Lint judges holds only inside a layer's `show` window and knows the new layer kinds.
- Examples: the paper fox now leaves home and walks into the forest (3 new images); new wooden bear, clay penguin and
  an eight-character turntable line-up; the promo cut shows all of them on a dark backdrop. The patchwork bear demo was removed.

## 0.1.1 (2026-12-05)

- `text` layer: hand-lettered message cards, words pop in at reading pace, highlighted words in an accent colour.
- Film fonts (`scene.fonts`) load before the first frame; ships Comic Relief AZ (Comic-Sans-like, with ə / Ə, OFL).
- `bg` layers: `focus` for vertical crop (re-frame 9:16 films to 4:5 from the same images) and plain `color` cards.
- Example: a 28 s promo cut from the three example films with music and a message card, made without any new image.

## 0.1.0 (2026-12-05)

First public release.

- Four style packs: felt, papercraft, patchwork, clay. A style is one `style.json`.
- fal.ai job queue with a cost table and an approval token: nothing is generated before the user agrees to the exact jobs.
  Works with `FAL_KEY` or through the fal MCP connector; finished outputs are reused as references without re-uploading.
- Local, free cut-outs with ISNet matting (keeps pale bellies and fibre halos, drops contact shadows); colour-key fallback.
- Pose sheets sliced per cell and aligned on the foot point, so replacement swaps never jump.
- Hybrid rigs from SAM 3 masks: fibre rims assigned to their nearest part, joint pivots found automatically,
  the body filled under each joint; blink and mouth overlays aligned to the base with ECC registration.
- Remotion engine: on-twos stepping, parallax camera, pop-up scale channels, flapping sprites, moving light glows,
  material blob wipes, dissolves, grain, captions in any language, logo end card.
- Self-review: lint (hero size, dead holds, safe zones), contact sheet, cut frames, safe-zone overlay, motion stats, loudness.
