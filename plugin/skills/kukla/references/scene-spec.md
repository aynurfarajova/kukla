# scene.json reference

Coordinates are fractions of the frame: `x` 0 = left, 1 = right; `y` 0 = top, 1 = bottom. Times are seconds
**inside the shot**. The engine steps every layer on `film.on` frames (2 = on twos).

```jsonc
{
  "film": {"name": "snow-bunny", "fps": 24, "on": 2, "width": 1080, "height": 1920, "style": "felt",
           "safe": "reels",          // keeps captions/actors clear of TikTok/Reels UI; "none" for YouTube/LinkedIn
           "camera_on": 2,           // 1 = smooth camera over stepped puppets
           "boil_px": 0.5,           // per-drawing hand jitter (0 = none). From the style
           "breathe": 0},             // idle scale for actors; keep 0 for puppets (no stretching)
  "assets": { /* filled by `kukla.py catalog` */ },
  "grade": {"tint": "#1b2a52", "tint_amount": 0.06, "vignette": 0.32, "grain": 0.035, "bloom": 0},
  "shadow": {"kind": "contact", "strength": 0.45, "width": 0.75},     // or "drop" with offset/blur (paper)
  "shots": [ /* see below */ ],
  "captions": [{"t0": 0.4, "t1": 2.8, "text": "…\n…", "y": 0.21}],   // film time; "\n" breaks the line; y = bottom of the text
  "caption_style": {"font": "Montserrat", "weight": 800, "size": 0.045, "color": "#fff8ee", "stroke": "#1b2238"},
  "end_card": {"logo": "assets/brand/logo.png", "title": "", "motto": "Beyond automation, into transformation",
               "dur": 2.5, "bg": "#f6f1e7", "color": "#1d2340", "accent": "#2f5bd3"},
  "audio": {"music": "audio/music.mp3", "music_gain": -6, "sfx": [{"file": "audio/sfx/pop.wav", "t": 1.2, "gain": -3}],
            "vo": [], "target_lufs": -14, "mix": "audio/mix.wav"},
  "loop": false                     // true: the opening shot dissolves back in at the end (seamless loop, no end card)
}
```

## Shot

```jsonc
{"id": "forest", "dur": 4.2,
 "in": {"kind": "blob_wipe", "asset": "wool", "dur": 0.6, "from": "tl"},  // or {"kind":"dissolve","dur":0.5} / {"kind":"cut"}
 "camera": {"from": {"x": 0.5, "y": 0.5, "zoom": 1.0}, "to": {"x": 0.47, "y": 0.52, "zoom": 1.07}, "ease": "inOut"},
 "grade": {"tint_amount": 0.1},     // optional per-shot override
 "layers": [ … back to front … ]}
```
An incoming transition overlaps the end of the previous shot by its `dur`. `blob_wipe`: the texture floods in from
`from` (tl, tr, bl, br, l, r) for the first half, then pulls away to the opposite side revealing the new shot.

## Layers

**bg** `{"kind":"bg","asset":"forest","depth":0,"overscan":1.08,"focus":0.62}`: full-frame image. `depth` 0 = far (moves least).
`focus` picks the vertical crop when the set is taller than the frame (re-framing a 9:16 film to 4:5 from the same
images: keep pixel sizes, shift every `y` and scale every `h`). A plain card: `{"kind":"bg","color":"#f6f1e7"}`.

**text** hand-lettered message, words pop in one by one:
```jsonc
{"kind": "text", "y": 0.1, "font": "Comic Relief AZ", "wps": 4.2,          // words per second (reading pace)
 "lines": [{"text": "1$-dan da az xərcləyərək", "t": 1.3, "size": 0.075,  // size: fraction of the short side
            "highlight": ["1$-dan", "az"], "accent": "#e07a2f"}]}
```
Fonts the film uses go in `"fonts": [{"family", "src", "weight"}]` at the top level; they load before the first frame.
The skill ships `fonts/ComicReliefAZ-Bold.ttf` (Comic-Sans-like, with ə).

**actor**
```jsonc
{"kind": "actor", "asset": "bunny",        // a rig or a cells asset
 "x": 0.42, "y": 0.9,                      // the FOOT point on the ground
 "h": 0.5,                                 // neutral height as a fraction of frame height
 "depth": 0.6, "flip": false,
 "track": [{"t": 2.6, "x": 0.42}, {"t": 3.6, "x": 0.5, "ease": "inOut"}],   // any of x, y, h, rot (sx/sy exist but stretch the puppet: avoid)
 "show": [0, 2.8],                         // optional: layer visible only in this shot-time window
 "cells": [{"t": 0, "cell": 0}, {"t": 1.4, "cell": 3}],                      // replacement swaps (cells assets)
 "cycle": {"cells": [0, 1, 2, 3], "fps": 12, "from": 2.0, "to": 4.0},        // walk/run/shiver loop
 "rig": {"ear_l": {"wave": [4, 0.35, 0]},                                    // [amp°, Hz, phase 0-1]
         "arm_r": {"keys": [{"t": 0.6, "a": 0}, {"t": 1.0, "a": -40, "ease": "settle"}, {"t": 2.2, "a": 0}]}},
 "overlays": {"blink": {"times": [0.4, 2.7], "dur": 0.13}},
 "idle": {"sway": 0},                       // a tiny sway is fine; breathing scale stretches the puppet
 "shadow": true,
 "light": {"brightness": 0.95, "warm": 0.2, "rim": "#ffcf8a"}}
```
Eases: `linear`, `in`, `out`, `inOut` (default), `settle` (overshoot then settle: pose-to-pose).
Rig angles are degrees, positive = clockwise. Keys and waves add up.

**prop** `{"kind":"prop","asset":"lantern","x":0.55,"y":0.9,"h":0.08,"track":[…]}`: bottom-centre anchored image.

**sprites** `{"kind":"sprites","asset":"snowflakes","count":80,"motion":"fall","speed":0.09,"size":[0.006,0.02],"depth":0.9,"wind":0.02,"seed":2}`
Extra keys: `cycle_fps` (step through the sheet's cells: flapping birds, fluttering leaves), `dir` (1 or -1 for drift),
`band` ([y0, y1] vertical band to spawn in), `opacity`.
`motion`: fall, float (dust, sparks rising), drift (sideways). Without `asset` the engine draws soft dots (distant snow only).
Bigger pieces move faster and blur: they read as near the lens.

**glow** `{"kind":"glow","x":0.79,"y":0.51,"r":0.09,"color":"#ffb35c","flicker":0.25,"depth":0}`: additive light for
lanterns, windows, fire. A `track` (x, y, strength) moves it with a puppet's lantern. Give it the same `depth` as the layer it sits on, or it slides off during camera moves.

**turntable** `{"kind":"turntable","asset":"tt_bear","x":0.5,"y":0.86,"h":0.4,"speed":120,"start":20,"dir":1,"platform":{"glow":"#4fd8ff","rx":0.46}}`:
a puppet spinning on a little platform, made from an 8-view turnaround sheet (or a front/back pair). `speed` in degrees
per second (stop-motion time, so it steps on twos; ~150 shows each of 8 drawings for about 0.3 s), `start` the angle at
t = 0, `dir` 1 or -1, `from` delays the start. `platform: false` hides the disc; `rx` is its radius as a share of the
puppet height. Track channels: `x`, `y`, `h`, `o` (opacity). Each angle shows the nearest real drawing: the puppet is
never squashed or stretched.

**backdrop** `{"kind":"backdrop","colors":["#090b15","#1a1035"],"glow":"#8b6cff","grid":0.05}`: a dark studio
background for promos: gradient, faint drifting grid (`cell`, `drift`), a slow light bloom and a vignette.

**video** `{"kind":"video","src":"assets/clips/fox.mp4","x":0.5,"y":0.5,"w":0.74,"h":0.741,"start":1.6,"glow":"#ff9a52"}`:
a finished film in a framed panel (rounded corners, glowing edge) that slides up when the shot starts. `start` = seconds
into the clip. Use it to show several films in one promo without re-rendering their shots.

Text extras: `weight` (100-900), `glow` (text-shadow colour), `out` (fade the layer out at this time); per line `chip`
(a pill behind every word: join words with a no-break space `\u00a0` to keep "0 video model" in one pill).

## Assets (written by the tools)

- `cells`: `{"type":"cells","dir":…,"cells":["00.png",…],"size":[w,h],"anchor":[ax,ay],"ref_h":…}` from `slice`
- `rig`: `{"type":"rig","dir":…,"base":"body.png","size":…,"foot":…,"height":…,"parts":[{id,img,x,y,pivot,z}],"overlays":{…}}` from `rig` / `overlay`
- `image`: `{"type":"image","src":…}` from `bg` (backgrounds, textures) or `prop` (with `size`)
- `sprites`: `{"type":"sprites","dir":…,"cells":[…]}` from `slice --grid`
- `turntable`: `{"type":"turntable","dir":…,"views":[{"img":"00.png"},…,{"img":"02.png","mirror":true}],"size":…,"anchor":…,"ref_h":…}` from `turntable`
  (views in turning order, one every 360/n degrees; `--order` sets it, `m` mirrors a view)
