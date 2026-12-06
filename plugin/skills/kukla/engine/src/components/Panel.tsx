import React from 'react';
import {OffthreadVideo, useCurrentFrame} from 'remotion';
import {src, useScene} from '../ctx';
import {ease, keyed, noise1} from '../lib';
import type {BackdropLayer, VideoLayer} from '../types';

/** Dark studio backdrop for promos: two-colour gradient, a faint drifting grid, a slow light bloom. */
export const Backdrop: React.FC<{l: BackdropLayer; t: number}> = ({l, t}) => {
  const {W, H} = useScene();
  const [c0, c1] = l.colors ?? ['#0a0c16', '#1b1034'];
  const g = l.grid ?? 0.06;
  const cell = (l.cell ?? 0.075) * W;
  const off = (t * (l.drift ?? 14)) % cell;
  const gx = 0.5 + 0.18 * noise1(t * 0.15, 21), gy = 0.35 + 0.12 * noise1(t * 0.12, 22);
  return (
    <div style={{position: 'absolute', inset: 0, background: `linear-gradient(160deg, ${c0}, ${c1})`}}>
      {g > 0 && <div style={{position: 'absolute', inset: -cell, transform: `translate(${off}px, ${off * 0.6}px)`, opacity: g,
        backgroundImage: 'linear-gradient(#ffffff 1px, transparent 1px), linear-gradient(90deg, #ffffff 1px, transparent 1px)',
        backgroundSize: `${cell}px ${cell}px`}} />}
      <div style={{position: 'absolute', left: gx * W - W * 0.6, top: gy * H - W * 0.6, width: W * 1.2, height: W * 1.2, borderRadius: '50%',
        background: `radial-gradient(closest-side, ${l.glow ?? '#7c5cff'}55, transparent)`}} />
      <div style={{position: 'absolute', inset: 0, background: 'radial-gradient(ellipse at 50% 45%, transparent 55%, rgba(0,0,0,0.55))'}} />
    </div>
  );
};

/** A finished clip shown in a framed panel (rounded corners, glowing edge), sliding up into place. */
export const VideoPanel: React.FC<{l: VideoLayer; t: number}> = ({l, t}) => {
  const {film, W, H, fps} = useScene();
  const frame = useCurrentFrame();
  const w = l.w * W, h = l.h * H;
  const x = keyed(l.track, 'x', t, l.x) * W - w / 2, y = keyed(l.track, 'y', t, l.y) * H - h / 2;
  const k = ease('settle', frame / fps / 0.45);
  const r = (l.radius ?? 0.035) * W;
  const glow = l.glow ?? '#7c5cff';
  return (
    <div style={{position: 'absolute', left: x, top: y + (1 - k) * H * 0.06, width: w, height: h, opacity: Math.min(1, frame / fps / 0.25),
      borderRadius: r, overflow: 'hidden', boxShadow: `0 0 0 ${W * 0.003}px ${glow}cc, 0 0 ${W * 0.05}px ${glow}66, 0 ${W * 0.03}px ${W * 0.06}px #000a`}}>
      <OffthreadVideo src={src(film, l.src)} startFrom={Math.round((l.start ?? 0) * fps)} muted style={{width: '100%', height: '100%', objectFit: 'cover'}} />
      <div style={{position: 'absolute', inset: 0, borderRadius: r, boxShadow: `inset 0 0 ${W * 0.02}px #0008`}} />
    </div>
  );
};
