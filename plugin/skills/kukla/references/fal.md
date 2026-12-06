# fal.ai: models, cost and the approval gate

## Models (rates checked 2026-12-02; refresh with the fal MCP `get_pricing` when in doubt)

| Key | Endpoint | Use | Price |
|---|---|---|---|
| image | google/nano-banana-2.1 | character, backgrounds, textures, props | $0.040 1K · $0.059 2K · $0.134 4K |
| edit | google/nano-banana-2.1/edit | anything with a reference: sheets, close-ups, variants, extra views | $0.042 1K · $0.061 2K · $0.135 4K (+ per extra reference) |
| image_alt | fal-ai/nano-banana-2 | fallback | $0.08 / image |
| edit_pro | fal-ai/nano-banana-pro/edit | fallback when 2.1 drifts on identity | $0.15 / image |
| cutout | fal-ai/birefnet/v2 (Matting) | optional; local ISNet matting is the default and free | ≈ $0.002 |
| segment | fal-ai/sam-3/image | rig part masks from text ("left ear") | $0.005 |
| depth | fal-ai/image-preprocessors/depth-anything/v2 | optional depth map | ≈ $0.005 |

Nano Banana 2.1 is token-priced: long prompts, extra references and "high" thinking cost more. `cost` adds a 15% margin.
2K is the default: sharp enough for 1080p with a camera push-in. Use 4K only for extreme close-ups.

## The gate

1. `kukla.py prompt …` / `kukla.py tool …` only queue jobs.
2. `kukla.py cost <film>` prints every pending job, its estimate, the total with margin, the spend so far and the
   film budget, plus an approval token (a hash of exactly these jobs).
3. Show that table to the user. Wait for an explicit yes in chat. Silence, a thumbs-up on something else or an earlier
   approval for other jobs is not a yes.
4. Run: `kukla.py gen <film> --approve <token>` (FAL_KEY) or the MCP path below. Editing any pending job changes the token.
5. A bad image is kept (renamed `_bad…`) and replaced only with `prompt … --replace`, which is a new job with a new estimate.

## MCP path (no FAL_KEY; claude.ai or Claude Code with the fal connector)

```
kukla.py jobs <film> --export --ready     # endpoint + input per job, refs shown as <upload path>
```
For each reference: fal `upload_file` (prepare_upload + PUT from the machine that has the file, or `request_upload`),
replace the placeholder with the returned URL. Submit the ready jobs together with `submit_jobs` (≤ 8), collect with
`wait_for_jobs`, then:
```
kukla.py ingest <film> <job id> <result url> [--more <extra mask urls>]
```
Jobs whose references are other jobs' outputs become ready after the first wave is ingested. References that are
outputs of finished jobs are exported with their fal CDN URL, so they need no upload. SAM 3 can return no mask for a
vague prompt ("scarf end"): name a visible, bounded part ("left ear", "tail", "right arm") and log the empty job.

## Prompt craft that matters for this pipeline

- Puppet images on **flat medium grey (#8a8a8a)**: local matting separates every material cleanly from it. White or
  black backgrounds swallow white wool or dark clay.
- Background variants use `set_variant` (keeps the set, no characters); puppet variants use `variant`.
- Turntables: one `turnaround` job per character (8 views, 2x4, 2K, $0.06) gives a real turn; a `back` view (1K) is
  only for a quick front/back flip. Check every sheet: the model often repeats one profile or reverses the order, then set
  `--order` (mirror a view with `m` to fill the missing side).
- For line-up characters, ask the character itself for a straight front (`--view "straight-on front view facing the camera, symmetrical"`).
- A set that shows studio stands or a table edge: regenerate with "the miniature world fills the whole frame edge to edge; no studio, no table, no stands" (`--extra`), or crop with `overscan`.
- Sheets: "strict grid", "wide empty space between cells", "same scale", "feet on the same baseline" are in the
  templates; keep pose lists short (≤ 8) or the model merges cells.
- Variants (blink, mouth): one change per variant, "keep everything else exactly the same". The overlay tool keeps only
  the changed region and warns when the edit drifted.
- Backgrounds: no characters, an open stage area where the puppet stands (`--stage lower` / `left` / `right`).
