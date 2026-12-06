# Character line-up: eight puppets on turntables

Five materials, eight original characters, each spinning on its own little turntable. **No 3D model, no video model:**
every character is two photos (front and back) and the turn is code.

| | |
|---|---|
| New characters | 4 at 1K (cardboard robot, patchwork chick, felt duckling, wooden pull-toy elephant) |
| Back views | 8 at 1K (`--kind back`), including the fox, bunny, bear and penguin from the other examples |
| fal.ai spend | **$0.49** (4 × $0.04 characters + 8 × $0.04 back views) |

```bash
K="python3 plugin/skills/kukla/scripts/kukla.py"
$K prompt films/lineup char_robot --style papercraft --kind character --res 1K \
   --view "straight-on front view facing the camera, symmetrical" --subject "a small cute robot puppet built from folded corrugated cardboard ..."
$K prompt films/lineup back_robot --style papercraft --kind back --res 1K --refs raw/char_robot.png
# cost → OK → generate → then:
$K turntable films/lineup --name tt_robot --front films/lineup/raw/char_robot.png --back films/lineup/raw/back_robot.png --mode front
```

`--mode quarter` is for characters drawn in a 3/4 view: the spin runs front 3/4 → mirrored front 3/4 → back 3/4 →
mirrored back 3/4, so one front and one back photo give four views. In `scene.json`:

```json
{"kind": "turntable", "asset": "tt_robot", "x": 0.5, "y": 0.86, "h": 0.4, "speed": 120, "platform": {"glow": "#4fd8ff"}}
```
`catalog.json` is the asset data the tool wrote for the eight characters.
