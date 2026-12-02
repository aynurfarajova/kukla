# Directing a 10-60 s puppet film

## Story skeleton (write it, don't ask for it)

| Length | Parts (seconds are a guide) |
|---|---|
| 10-15 s | hook (2) → want/problem (3) → try (4) → payoff (3) |
| 20 s | hook (2.5) → want (4) → try & fail (5) → turn (4) → payoff (4.5) |
| 30-40 s | hook → want → try 1 → try 2 (worse) → low point → turn → payoff → button (tiny after-joke) |
| 60 s | the 30-40 s skeleton with a side character and a third try |

Every part is caused by the one before. The want is shown before the first try; the payoff answers it on screen
(the object or gesture is drawn into a generated image, never pasted in code). For NeuroPuls reels: one concrete,
true idea per film, said in plain words on screen; no questions to the viewer on screen, no "learn more" ad copy.

## Shots

- Cut only for a reason: a new place, a true close-up (hero > 2× bigger than before), or a reaction from a new view.
  Otherwise one shot with a slow push-in.
- One place = one main background + views generated from it (`background_view` with the main bg as reference).
- Sizes: wide (hero ≥ 30% of the short side), medium (≥ 45%), close-up from a `closeup` sheet. Opening and payoff are
  wides or mediums, never tiny.
- Portrait 9:16: stage the hero in the middle band (y 0.55-0.8 for feet); captions above the bottom UI strip.

## Plan the fewest images

| Need | Image |
|---|---|
| Character look | 1 `character` (also the rig base if limbs sit close to the body) |
| Small life (ears, arms, tail, blink) | rig from the character + 1 `variant` (eyes closed) + SAM masks |
| Big poses (crouch, jump, turn, shiver) | 1 `sheet` of 4-8 poses per action group |
| Close reactions | 1 `closeup` sheet of 2-4 expressions |
| Places | 1 `background` per place (+1 `background_view` per extra angle) |
| Material wipe | 1 `texture` from the style's transition texture |
| Snow, sparkles, leaves | 1 `fx` sheet (or engine dots for distant snow) |

A 20 s film is typically 5-8 images ≈ $0.35-0.60 with Nano Banana 2.1 at 2K.

## Pose sheet poses (write them as poses, not actions)

Good: "standing neutral, arms down", "crouching low, ears flat back, hugging itself", "mid-jump, arms up, feet tucked",
"three-quarter back view looking over its shoulder". Bad: "walking around", "being sad". The first pose is the neutral
one (`--neutral 0`); its height defines `h` for every cell.

## Timing

A beat is 1-1.5 s; hold no pose longer than ~2 s without a local motion (blink, ear flick, breathing is not enough alone).
Anticipation: a small opposite move 2-4 drawings before a big one. Settle: `"ease": "settle"` on the arriving key.
Leave 0.3 s of stillness before a twist and land the twist on a music accent.
