import {Easing, random} from 'remotion';
import type {Ease, Key, Scene} from './types';

export const ease = (e: Ease | undefined, x: number): number => {
  const t = Math.min(1, Math.max(0, x));
  switch (e) {
    case 'linear': return t;
    case 'in': return Easing.in(Easing.cubic)(t);
    case 'out': return Easing.out(Easing.cubic)(t);
    case 'settle': return Easing.out(Easing.back(1.6))(t);   // pose-to-pose with a small overshoot and settle
    case 'inOut':
    default: return Easing.inOut(Easing.cubic)(t);
  }
};

/** Value of `prop` at time t from keyframes; holds before the first and after the last key. */
export const keyed = (keys: Key[] | undefined, prop: string, t: number, base: number): number => {
  if (!keys || keys.length === 0) return base;
  const ks = keys.filter((k) => typeof k[prop] === 'number') as (Key & Record<string, number>)[];
  if (ks.length === 0) return base;
  if (t <= ks[0].t) return ks[0][prop] as number;
  for (let i = 0; i < ks.length - 1; i++) {
    const a = ks[i], b = ks[i + 1];
    if (t <= b.t) {
      const u = (t - a.t) / Math.max(1e-6, b.t - a.t);
      return (a[prop] as number) + ((b[prop] as number) - (a[prop] as number)) * ease(b.ease as Ease, u);
    }
  }
  return ks[ks.length - 1][prop] as number;
};

/** Stop-motion stepping: hold every drawing for `on` frames. */
export const stepped = (frame: number, on: number) => Math.floor(frame / Math.max(1, on)) * Math.max(1, on);

export const rnd = (seed: string | number) => random(String(seed));

/** Smooth 1D value noise in [-1, 1]. */
export const noise1 = (x: number, seed = 0) => {
  const i = Math.floor(x), f = x - i;
  const a = rnd(`${seed}:${i}`) * 2 - 1, b = rnd(`${seed}:${i + 1}`) * 2 - 1;
  const s = f * f * (3 - 2 * f);
  return a + (b - a) * s;
};

export type Placement = {shot: number; start: number; dur: number; inDur: number};

/** Shot start times in seconds. An incoming transition overlaps the end of the previous shot. */
export const timeline = (sc: Scene): {shots: Placement[]; endCardStart: number; total: number} => {
  const out: Placement[] = [];
  let t = 0;
  sc.shots.forEach((s, i) => {
    const tr = s.in && s.in.kind !== 'cut' && i > 0 ? s.in.dur ?? 0.5 : 0;
    const start = i === 0 ? 0 : t - tr;
    out.push({shot: i, start, dur: s.dur, inDur: tr});
    t = start + s.dur;
  });
  const endCardStart = t;
  const total = t + (sc.end_card ? sc.end_card.dur : 0);
  return {shots: out, endCardStart, total};
};

export const hexToRgb = (hex: string) => {
  const h = hex.replace('#', '');
  return [parseInt(h.slice(0, 2), 16), parseInt(h.slice(2, 4), 16), parseInt(h.slice(4, 6), 16)];
};
