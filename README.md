<div align="center">

# kukla

**Stop-motion puppet films from one line.**<br>
fal.ai draws the puppets and the sets. Code moves them. You approve every cent.

<img src="docs/media/papercraft.gif" height="300" alt="A paper fox leaves its cottage and walks into a paper forest"> <img src="docs/media/wooden.gif" height="300" alt="A wooden toy bear wakes up on a workbench, waves and hops"> <img src="docs/media/clay.gif" height="300" alt="A clay penguin waddles, belly-slides and catches a snowflake"> <img src="docs/media/felt.gif" height="300" alt="A felt bunny brings a lantern to a cold squirrel">

*Papercraft · Wooden toy · Clay · Felt. Each film cost **$0.26 – $0.56** in image generation. No video model was used.*

<img src="docs/media/lineup.gif" width="560" alt="Eight puppets in five materials spinning on turntables">

*Eight characters, five materials, each turning on a turntable. One 8-view sheet per character, the turn is code.*<br>
▶ [Watch the 39 s promo cut](docs/media/promo_720.mp4): all of it in one video, made with $0.00 of new images.

[Install](#install) · [How it works](#how-it-works) · [Styles](#styles) · [Examples](examples/) · [Docs](plugin/skills/kukla/references/)

</div>

---

*Kukla* is Azerbaijani for "puppet". It is a [Claude Code](https://claude.com/claude-code) plugin: you describe a film,
Claude directs it, and kukla does the craft.

```
> /kukla a felt bunny brings a lantern to a cold squirrel, 20 s, vertical, Azerbaijani captions
```

## Why it is different

- **Images for the look, code for the motion.** No video model guessing frames: a handful of generated images are cut
  out, rigged and animated deterministically in [Remotion](https://remotion.dev). Characters stay on model, motion is
  exactly as directed, and a re-render costs nothing.
- **No video model at all.** Veo or Kling bill per second of footage and re-roll the whole clip for every change.
  kukla pays for a few still images once; every second after that is code, and a re-render is free.
- **Hybrid rigs.** Ears, arms and tails become separate parts with joints found automatically, plus blink overlays.
  One image gives seconds of life; pose sheets are used only for big actions. Fewer images, lower cost.
- **A cost gate you can trust.** Every job is listed with its price before anything runs, and the approval token is a
  hash of exactly those jobs. Edit one prompt and the old approval is void.
- **Free, local cut-outs.** ISNet matting on your machine keeps fuzzy fibres and pale details and drops studio shadows.
- **Turntables from one sheet.** An 8-view turnaround sheet becomes a puppet that turns on a little platform, for
  character line-ups, galleries and promos. Real drawings at every angle, nothing stretched.
- **It checks its own work.** Lint for tiny heroes, dead holds and platform safe zones; contact sheets, cut frames and
  motion stats before anything is delivered.

## How it works

<img src="docs/media/pipeline.jpg" alt="character, pose sheet, hybrid rig, set, film">

```mermaid
flowchart LR
  A[one-line idea] --> B[director's plan<br/>beats · shots · asset list]
  B --> C{cost table<br/>+ your OK}
  C -->|approved| D[fal.ai<br/>Nano Banana 2.1 · SAM 3]
  D --> E[local matting<br/>slice · rig · overlays]
  E --> F[scene.json]
  F --> G[Remotion<br/>on twos · parallax · wipes · grain]
  G --> H[self-review<br/>contact · cuts · safe zone]
  H --> I[MP4 + post text]
```

| Step | What happens |
|---|---|
| Plan | Claude writes beats and a shot list and plans the **fewest** images: a character, one or two pose sheets, sets, a material texture. |
| Approve | `kukla cost` prints every job and price. Nothing is generated until you say yes. |
| Generate | Nano Banana 2.1 with the approved character as reference for every later image; SAM 3 for rig masks. |
| Build | Local matting, pose sheets aligned on the foot point, rigs with automatic pivots, blink overlays registered to the base image. |
| Animate | `scene.json` → Remotion: stop-motion stepping on twos, camera moves with parallax, pop-ups that rise from the page, flapping sprites, moving lantern light, material blob wipes, captions, logo end card. |
| Review | Lint, contact sheet, cut frames, safe-zone overlay, longest still, loudness. Then the MP4 and a ready post text. |

## Install

In Claude Code:

```
/plugin marketplace add aynurfarajova/kukla
/plugin install kukla@neuropuls
```

Then ask Claude to "set up kukla" (it runs `kukla.py setup`), or run it yourself:

```bash
python3 ~/.claude/plugins/cache/neuropuls/kukla/*/skills/kukla/scripts/kukla.py setup
```

Requirements: Node 18+, ffmpeg, Python 3.10+. Setup installs the render engine (~250 MB) and the matting model (~170 MB, once).

**fal.ai access**, either one:

- `export FAL_KEY=...` from your [fal.ai dashboard](https://fal.ai/dashboard/keys), or
- the fal connector in Claude.

## Use

Say what you want. kukla asks only for what is missing (style, length, size, captions, sound, budget), shows the cost,
and works through to a reviewed MP4.

```
> make a 3 second papercraft clip: a fox pops up from a book, 4:5 for LinkedIn
> /kukla a wooden toy bear wakes up on a workbench and waves, 6 s, 4:5
> make a turntable line-up of my four characters on a dark background
```

## Styles

| id | Look |
|---|---|
| `felt` | needle-felted wool puppets, fuzzy fibre halos, cosy miniature sets |
| `papercraft` | layered cut paper, pop-up sets, soft paper shadows |
| `patchwork` | stitched cotton prints, running stitches, buttons and felt appliqué |
| `clay` | hand-sculpted plasticine with fingerprints and soft sheen |
| `wooden` | hand-carved beech toys, ball joints on pegs, painted details, warm workshop light |

A style is one `style.json`: material, camera, prompt templates, light presets, transition texture, grade, motion and
shadow. Copy a folder to make your own.

## What it costs

Measured on the [examples](examples/), Nano Banana 2.1 at 2K:

| Film | Images | Masks | fal.ai |
|---|---|---|---|
| [Fənər](examples/fener-felt-lantern), felt, 17.6 s, 3 shots | 9 | 4 | $0.56 |
| [Paper fox](examples/papercraft-fox), 9 s, 3 shots | 8 | 3 | $0.48 |
| [Wooden bear](examples/wooden-bear), 6 s | 4 | 3 | $0.26 |
| [Clay penguin](examples/clay-penguin), 6 s (one set generated twice) | 5 | 2 | $0.31 |
| [Character line-up](examples/character-lineup), 8 turntables × 8 views | 4 + 8 sheets | 0 | $0.65 |
| [Promo cut](examples/promo-cut), 39 s, all of the above | 0 | 0 | $0.00 |

For scale: 6 seconds from a video model cost about $0.84 (Kling 3) to $2.40 (Veo 3.1) per take, at fal.ai list prices in December 2026.

Cut-outs, rigging, animation and rendering run locally and are free.

## Repository

```
plugin/skills/kukla/
  SKILL.md                 workflow and rules Claude follows
  references/              scene spec, directing, fal + cost gate, rigs, quality checks
  styles/<id>/style.json   style packs
  scripts/kukla.py         CLI: init · prompt · tool · cost · gen · ingest · cutout · slice · rig · overlay · bg · prop · turntable · catalog · lint · sound · render · review
  scripts/kuklalib/        jobs, prompts, matting, slicing, rigs, scene lint, sound, review
  engine/                  Remotion project that renders scene.json
examples/                  four films, a turntable line-up and a promo cut, with every prompt and scene
tests/                     offline pipeline tests (no network, no credits)
```

## License

[MIT](LICENSE). Use it for personal and commercial films.

<div align="center">
<br>
Made by <b>Aynur Farajova, PhD</b> · <a href="https://github.com/aynurfarajova">NeuroPuls AI Agency</a><br>
<i>Beyond automation, into transformation.</i>
</div>
