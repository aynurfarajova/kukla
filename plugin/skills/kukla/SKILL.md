---
name: kukla
description: Make a short stop-motion puppet film (felt, papercraft, patchwork, clay, wooden toy) from one line - fal.ai draws the puppets and sets, code moves them in Remotion, with a cost estimate and the user's OK before any credit is spent. Use when the user asks for a stop-motion, felt, papercraft or claymation short, reel or animated story, or says "kukla ilə" / "make … with kukla".
---

# kukla: stop-motion films, images from fal.ai, motion in code

**Images make it look right; code makes it move.** A style pack fixes the look (material, camera, light, prompt templates).
fal.ai generates a few key images: character sheet, replacement pose sheets, backgrounds, a material texture.
Python cuts them out locally (ISNet matting, free), slices sheets into foot-anchored cells and builds **hybrid rigs**
(ears, arms, tail as separate parts with automatic pivots, blink overlays registered to the base image). Remotion renders `scene.json` on twos with camera moves, parallax, sprites,
glows, material wipes, grain, captions and an end card. Fewer images than pure replacement animation, so a film is cheap.

`$K` below = `python3 <this skill>/scripts/kukla.py`. Every command has `-h`.

## 0. Hard rules

1. **No spending without an OK.** Before any fal call, run `$K cost <film>` and show the user the table (each job,
   model, price, total with margin, film budget). Generate only after the user explicitly agrees in chat. Any later
   job gets its own estimate and OK. Never re-run a job to "retry" silently: a failed image is a new job, new estimate.
2. **Prompts only from the style templates** (`$K prompt`). You fill slots (subject, poses, scene, light, view, change);
   you never write style text of your own. `--extra` is for one short story-specific clause only.
3. **One character, one reference.** Every sheet, close-up, variant and rig base is generated with the approved
   character sheet as `--refs`. Every extra background view uses the main background as `--refs`.
4. **The image model never draws text, logos, real people or franchise characters.** Captions, titles and the end card
   are set by code. Steer real or famous characters to an original.
5. **Never show the user an unchecked render.** Look at stills (`$K render --still`, `$K review` sheets) before delivery.
   You cannot hear: say "not listened" and report the measured loudness instead.
6. **Read whole files.** If a tool output is cut, read the rest before acting.

## 1. Intake (ask everything missing in one go, then work through)

| Item | Default |
|---|---|
| Style | list with `$K styles --lang <user lang>`; recommend the best fit for the story |
| Story | a title or one line is enough: write the beats yourself (references/directing.md) |
| Length | 20 s (10-60 s). Under 30 s: 2-4 shots |
| Size | portrait 1080×1920 for Reels/TikTok, landscape for YouTube/X, feed 4:5 for LinkedIn |
| Text | captions in the user's language (Azerbaijani by default for NeuroPuls), or none |
| Sound | music from the user's library + a few foley cues, or silent |
| End card | logo + motto (NeuroPuls: "NeuroPuls AI Agency — Beyond automation, into transformation") |
| Budget | $3 default; the film stops for approval if an estimate would pass it |

If the user said how to proceed (or is away), take the defaults, state them at the top, and carry on.

## 2. Workflow

| Step | Do | Read |
|---|---|---|
| 0 | First time only: `$K setup` (render engine + matting model). Check `$K styles`. Worked films with every prompt: `examples/` in the repo | |
| 1 | `$K init <film> --style <id> --size <s> --dur <sec> --lang <l> --budget <usd>` | |
| 2 | Director's plan in `<film>/plan.md`: logline, beats with seconds, shot list (place, view, size, action), asset list. Plan the **minimum** images: 1 character, 1 rig base (often the character itself), 1-2 pose sheets, 1-3 backgrounds, 1 texture | directing.md |
| 3 | Queue the character (and main background) only: `$K prompt <film> char --kind character --subject "..."` | |
| 4 | `$K cost` → show → **wait for OK** → generate (§3). Look at the character; if wrong, fix the slot text and requeue it (new estimate) | fal.md |
| 5 | Queue the rest with `--refs raw/char.png`: sheets (`--kind sheet --poses "a|b|c|d"`), variant for blink (`--kind variant --change "eyes gently closed"`), backgrounds, texture. Segmentation for rig parts: `$K tool <film> seg_ear_l --model segment --src raw/char.png --text "left ear"`. `$K cost` → show → OK → generate | fal.md |
| 6 | Process: `$K slice` (look at `out/slice_*.jpg`), `$K rig` (parts from masks), `$K overlay` (blink; auto-aligned, auto region), `$K bg`, `$K prop`, `$K slice --grid` for fx sprites; then **always** `$K catalog` again after any re-processing, or scene.json keeps the old asset data | rig.md |
| 7 | Write `scene.json` shots (layers, tracks, rig motion, overlays, sprites, glows, camera, transitions, captions, end card) | scene-spec.md |
| 8 | `$K lint` until clean → `$K render <film> --still <t>` at key moments, look → `$K render --preview` → `$K review` (contact, cuts, safe zone, motion stats) → fix → again | quality.md |
| 6b | Character line-up / turntable (optional): one 8-view sheet per character (`--kind turnaround --refs raw/char.png`, 2K), then `$K turntable <film> --name tt_x --sheet raw/turn_x.png`. Look at the sheet first: image models often repeat a side or swap the order, so pass the real turn with `--order 0,1,2,3,4,5,2m,1m` (`m` = mirrored, fills a missing side). The spin is code: no 3D model, no video model | scene-spec.md |
| 9 | Sound: put music/sfx paths in `scene.json` `audio` → `$K sound <film>` → numbers in the report | |
| 10 | `$K render <film>` (full quality) → `$K review` once more → deliver | |

## 3. Running fal jobs

- **fal MCP connected (claude.ai / Claude Code with the fal connector):** `$K jobs <film> --export --ready` prints each
  ready job's endpoint and input. Upload each reference with the fal upload tool, put the URL in `image_urls`/`image_url`,
  run with `submit_jobs` (up to 8 in parallel), wait with `wait_for_jobs`, then `$K ingest <film> <id> <url>`
  (`--more <url2> ...` for extra SAM masks). Jobs whose references don't exist yet are not ready: run them in the next wave.
- **FAL_KEY in the environment:** `$K gen <film> --approve <token>`; the token printed by `cost` must match, so the user
  approved exactly these jobs. Runs dependency waves in order.
- Spend is logged in `jobs/ledger.json`; `cost` shows it.

## 4. Motion language (what makes it feel hand-made)

- Everything steps **on twos** (12 drawings/s); the camera too, unless `film.camera_on: 1`.
- **Rig for small life, sheets for big actions:** ears, arms, tail, scarf ends wave ±4-25° around their joints; blinks
  every 2-4 s. A stand, a jump, a crouch, a turn is a pose-sheet cell swap.
- **Never stretch a puppet.** No squash and stretch, no pop-up scaling, no breathing scale: on a puppet made of felt,
  paper, wood or clay it reads as rubber. Bodies change only by swapping drawings; things appear with a move or a fade.
- **Walks:** an 8-pose sheet (contact, down, passing, up × 2) sliced with `--anchor body`, cycled at 8 fps, so the body
  stays steady and only the legs change. Keep the travel speed close to one stride per cycle or the feet slide.
- A new beat every 1-1.5 s (look, blink, ear flick, step, prop moves). No hold over ~2 s without a local motion.
- Pose to pose with `"ease": "settle"` for overshoot and settle; anticipation before big moves (small opposite key).
- Hero big: ≥ 30% of the short side in wides, ≥ 45% in mediums. Feet always on the ground point; contact shadow on.
- Effects (snow, sparkles, dust, birds) as sprites from a generated fx sheet (`cycle_fps` flaps wings); dots only for distant snow.
- Light that moves with a puppet (a lantern) is a `glow` layer with a `track`; a light that sits on the set uses the set's `depth`.
- Papercraft pop-ups: the puppet rises from behind the page edge (`y` track with `"ease": "settle"`), never a vertical scale.
- Switch a puppet between its rig and its pose cells inside one shot with two actor layers and `show: [t0, t1]`.
- Re-cut, re-frame or combine finished films without new images: copy their assets into one film, prefix asset ids,
  stack the shots; change the aspect with `focus` on sets and remapped `y`/`h` (see scene-spec.md). Zero fal cost.
- A message card is a `bg` colour + `text` layer (words pop in at reading pace) + the puppets waving; never draw text
  with the image model.
- A character "turning around" is a `turntable` layer (8 drawings from one turnaround sheet, shown on twos on a small
  platform). Use it for line-ups and galleries; a turn inside a story is still a pose-sheet cell.
- Every film of one delivery shares one aspect (all 4:5 for LinkedIn): re-frame a 9:16 film from its own images with
  `focus` and remapped `y`/`h` before putting it in a promo; never show a mixed-size set.
- Promo cuts: render each film, then show them as framed `video` panels on a `backdrop`, with the real numbers
  (images used, spend from the ledger) as text chips. Zero fal cost.
- Material wipe (`blob_wipe`) with the style's generated texture between places; cuts within a place; dissolve for time.

## 5. Delivery

Final message in the user's language: what the film is (title, logline, style, length, size, shots); images used and
regenerated, **total fal spend** from the ledger; checks (lint, contact sheet, cuts, safe zone, longest still, loudness,
"listening: not listened by the agent"); what you are least happy with; where the files are. For NeuroPuls posts also
write a short post text (LinkedIn / Instagram) without asking.
Never put spend before consent: a job that fails or comes back empty is reported, logged in the ledger, and only redone
after a new estimate and OK.
