# Character line-up: eight puppets on turntables

Five materials, eight original characters, each turning on its own little turntable. **No 3D model, no video model:**
every character is one 8-view turnaround sheet (front, 3/4, profile, back 3/4, back, …) and the turn is code: each
angle shows the nearest real drawing, held on twos. Nothing is squashed or stretched.

| | |
|---|---|
| New characters | 4 at 1K (cardboard robot, patchwork chick, felt duckling, wooden pull-toy elephant) |
| Turnaround sheets | 8 at 2K, one per character (also the fox, bunny, bear and penguin of the other examples) |
| fal.ai spend | **$0.65** (4 × $0.04 characters + 8 × $0.06 sheets) |

```bash
K="python3 plugin/skills/kukla/scripts/kukla.py"
$K prompt films/lineup char_robot --style papercraft --kind character --res 1K \
   --view "straight-on front view facing the camera, symmetrical" --subject "a small cute robot puppet built from folded corrugated cardboard ..."
$K prompt films/lineup turn_robot --style papercraft --kind turnaround --refs raw/char_robot.png --subject "the cardboard robot puppet"
# cost → OK → generate → look at the sheet → then:
$K turntable films/lineup --name tt_robot --sheet films/lineup/raw/turn_robot.png
```

The image model does not always keep the asked order or draws one profile twice. Look at the sheet and give the real
turn: `--order 0,1,2,3,4,5,2m,1m` (`m` = mirrored, to fill the missing side). In this line-up the bear, penguin and
chick needed it. In `scene.json`:

```json
{"kind": "turntable", "asset": "tt_robot", "x": 0.5, "y": 0.86, "h": 0.4, "speed": 150, "platform": {"glow": "#4fd8ff"}}
```
`catalog.json` is the asset data the tool wrote for the eight characters.
