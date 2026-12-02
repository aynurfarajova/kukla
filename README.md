# kukla

**Stop-motion puppet films from one line.** fal.ai draws the puppets and sets, code moves them in Remotion,
and nothing is spent before you approve the estimate.

*Kukla* is Azerbaijani for "puppet".

## What it does

1. Writes the story beats and a shot list from a title or one line.
2. Generates a handful of images on fal.ai in a fixed material style (felt, papercraft, clay): a character, pose
   sheets, backgrounds, a material texture. It shows a **cost table first** and waits for your OK.
3. Cuts them out locally, slices pose sheets into foot-anchored cells and builds **hybrid rigs**: ears, arms and
   tails become separate parts with joints, plus blink overlays, so one image animates for seconds.
4. Renders `scene.json` with Remotion: on-twos stepping, camera moves with parallax, falling snow and dust,
   flickering lantern glows, material wipes between places, film grain, captions in your language, and an end card
   with your logo and motto.
5. Reviews its own render from stills (contact sheet, cut frames, safe zones, dead holds, loudness) before delivery.

A 20-second film is typically 5-8 images: about **$0.35-0.60** with Nano Banana 2.1 at 2K.

## Install (Claude Code)

```
/plugin marketplace add <github-user>/kukla
/plugin install kukla@neuropuls
```
Then once: `python3 ~/.claude/plugins/cache/neuropuls/kukla/*/skills/kukla/scripts/kukla.py setup`
(Node 18+, ffmpeg, Python 3.10+ with numpy, pillow, opencv-python-headless; about 250 MB for the render engine).

**fal access**, either:
- `export FAL_KEY=…` (fal.ai dashboard → Keys), or
- the fal MCP connector in Claude.

## Use

> Make a 20 s felt film with kukla: a bunny brings a lantern to a cold squirrel. Portrait, Azerbaijani captions.

Or name it: `/kukla`. kukla asks for anything missing in one go, shows the cost, and works through to a reviewed MP4.

## Styles

| id | look |
|---|---|
| felt | needle-felted wool puppets, fuzzy fibres, cosy miniature sets |
| papercraft | layered cut paper, pop-up sets, soft paper shadows |
| clay | hand-sculpted plasticine with fingerprints and soft sheen |

A style is one `style.json`: material, camera, prompt templates, light presets, grade, motion and shadow settings.
Add your own by copying a folder.

## Files

```
plugin/skills/kukla/
  SKILL.md                 workflow and rules for Claude
  references/              scene spec, directing, fal + cost gate, rigs, quality checks
  styles/<id>/style.json   style packs
  scripts/kukla.py         CLI (init, prompt, cost, gen, ingest, cutout, slice, rig, overlay, bg, lint, sound, render, review)
  scripts/kuklalib/        fal jobs, prompts, asset processing, rigs, scene lint, sound, review
  engine/                  Remotion project that renders scene.json
```

## Licence

© 2026 NeuroPuls AI Agency. Licence to be decided before publishing.
