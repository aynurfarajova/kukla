# Contributing

Thanks for helping. Three rules keep kukla good:

1. **Look at what you change.** Any change to matting, rigs or the engine comes with a still or a preview in the PR.
2. **Original work only.** No prompts, code, style packs or assets copied from other tools or films.
3. **Never spend without consent.** Code that calls fal.ai goes through the queue and its approval token.

Setup:

```bash
pip install numpy pillow opencv-python-headless scipy "rembg[cpu]" pytest
cd plugin/skills/kukla/engine && npm install
pytest -q tests
```

New style pack: copy `plugin/skills/kukla/styles/felt/` to a new folder, edit `style.json`
(material, camera, templates, light, transition texture, grade, motion, shadow), make a 2-3 second clip with it and add
it to `examples/`.
