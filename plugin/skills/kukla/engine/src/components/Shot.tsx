import React from 'react';
import {AbsoluteFill, Img, useCurrentFrame} from 'remotion';
import {src, useScene} from '../ctx';
import {ease, keyed, noise1, rnd, stepped} from '../lib';
import type {BgLayer, Cam, GlowLayer, Layer, Shot as ShotT, SpritesAsset, SpritesLayer} from '../types';
import {Actor} from './Actor';
import {TextView} from './Text';
import {Turntable} from './Turntable';
import {Backdrop, VideoPanel} from './Panel';

const parallax = (depth: number | undefined) => 0.82 + 0.36 * (depth ?? 0.5);   // far layers move less

const camAt = (s: ShotT, t: number): Cam => {
  const f = s.camera?.from ?? {x: 0.5, y: 0.5, zoom: 1};
  const to = s.camera?.to ?? f;
  const u = ease(s.camera?.ease ?? 'inOut', t / s.dur);
  return {x: f.x + (to.x - f.x) * u, y: f.y + (to.y - f.y) * u, zoom: f.zoom + (to.zoom - f.zoom) * u, rot: (f.rot ?? 0) + ((to.rot ?? 0) - (f.rot ?? 0)) * u};
};

const Bg: React.FC<{l: BgLayer}> = ({l}) => {
  const {scene, film, W, H} = useScene();
  const a = scene.assets[l.asset];
  if (!a && l.color) return <div style={{position: 'absolute', inset: -W * 0.05, background: l.color}} />;
  if (!a || a.type !== 'image') return null;
  const o = l.overscan ?? 1.08;
  // focus: vertical crop position when the set image is taller than the frame (0 = top, 1 = bottom)
  return <Img src={src(film, a.src)} style={{position: 'absolute', left: (W - W * o) / 2, top: (H - H * o) / 2, width: W * o, height: H * o, objectFit: l.fit ?? 'cover',
    objectPosition: `50% ${(l.focus ?? 0.5) * 100}%`}} />;
};

const Sprites: React.FC<{l: SpritesLayer; t: number; seed: string}> = ({l, t, seed}) => {
  const {scene, film, W, H} = useScene();
  const a = l.asset ? (scene.assets[l.asset] as SpritesAsset) : undefined;
  const items = [];
  const sd = `${seed}:${l.seed ?? 1}`;
  for (let i = 0; i < l.count; i++) {
    const r = (k: string) => rnd(`${sd}:${i}:${k}`);
    const sz = (l.size[0] + (l.size[1] - l.size[0]) * r('s') ** 2) * H;
    const near = sz / (l.size[1] * H);                         // bigger flakes read as nearer: faster and softer
    const sp = l.speed * (0.55 + 0.9 * r('v')) * (0.6 + 0.8 * near);
    const band = l.band ?? [0, 1];
    let px = r('x'), py = band[0] + (band[1] - band[0]) * r('y');
    if (l.motion === 'fall') {
      py = ((py + sp * t) % 1.15) - 0.075;
      px = px + (l.wind ?? 0) * t * (0.5 + near) + 0.012 * noise1(t * 0.6 + i, 3);
    } else if (l.motion === 'float') {
      py = py - sp * 0.4 * t + 0.02 * noise1(t * 0.4 + i, 5);
      px = px + 0.02 * noise1(t * 0.3 + i * 1.7, 9);
      py = ((py % 1.1) + 1.1) % 1.1 - 0.05;
    } else {
      px = (((px + (l.dir ?? 1) * sp * t) % 1.15) + 1.15) % 1.15 - 0.075;
      py = py + 0.015 * noise1(t * 0.5 + i, 4);
    }
    px = ((px % 1.1) + 1.1) % 1.1 - 0.05;
    const blur = near > 0.75 ? (near - 0.75) * sz * 0.35 : 0;
    const op = (l.opacity ?? 0.95) * (0.55 + 0.45 * near);
    const style: React.CSSProperties = {position: 'absolute', left: px * W - sz / 2, top: py * H - sz / 2, width: sz, height: sz, opacity: op, filter: blur ? `blur(${blur}px)` : undefined};
    items.push(a && a.cells?.length
      ? (l.cycle_fps
          // flapping/fluttering: step through the sheet's cells; keep orientation, face the travel direction
          ? <Img key={i} src={src(film, `${a.dir}/${a.cells[(Math.floor(r('c') * a.cells.length) + Math.floor(t * l.cycle_fps)) % a.cells.length]}`)}
              style={{...style, objectFit: 'contain', transform: `scaleX(${l.dir === -1 ? -1 : 1}) rotate(${6 * noise1(t + i, 8)}deg)`}} />
          : <Img key={i} src={src(film, `${a.dir}/${a.cells[Math.floor(r('c') * a.cells.length)]}`)} style={{...style, objectFit: 'contain', transform: `rotate(${r('r') * 360 + t * 20 * (r('d') - 0.5)}deg)`}} />)
      : <div key={i} style={{...style, borderRadius: '50%', background: `radial-gradient(circle at 35% 35%, ${l.color ?? '#ffffff'}, ${l.color ?? '#e8eefc'} 55%, rgba(220,230,255,0.0) 72%)`}} />);
  }
  return <>{items}</>;
};

const Glow: React.FC<{l: GlowLayer; t: number}> = ({l, t}) => {
  const {W, H} = useScene();
  const fl = 1 + (l.flicker ?? 0) * (0.6 * noise1(t * 7, 11) + 0.4 * noise1(t * 2.3, 12));
  const r = l.r * H * (0.97 + 0.06 * fl);
  const gx = keyed(l.track, 'x', t, l.x), gy = keyed(l.track, 'y', t, l.y);
  const gs = keyed(l.track, 'strength', t, l.strength ?? 0.85);
  return <div style={{position: 'absolute', left: gx * W - r, top: gy * H - r, width: r * 2, height: r * 2, borderRadius: '50%', mixBlendMode: 'screen',
    opacity: Math.max(0, Math.min(1, gs * fl)), background: `radial-gradient(closest-side, ${l.color}cc, ${l.color}55 40%, ${l.color}00)`}} />;
};

export const ShotView: React.FC<{shot: ShotT; index: number}> = ({shot, index}) => {
  const {scene, W, H, fps, on} = useScene();
  const frame = useCurrentFrame();
  const sf = stepped(frame, on);
  const t = sf / fps;                                     // stop-motion time: everything moves on `on`s
  const camOn = scene.film.camera_on ?? on;
  const tc = stepped(frame, camOn) / fps;
  const cam = camAt(shot, Math.min(tc, shot.dur));
  const step = Math.floor(frame / on);

  const wrap = (l: Layer, i: number, child: React.ReactNode) => {
    const p = parallax((l as {depth?: number}).depth ?? (l.kind === 'bg' ? 0 : 0.6));
    const z = 1 + (cam.zoom - 1) * p;
    const dx = -(cam.x - 0.5) * W * p, dy = -(cam.y - 0.5) * H * p;
    return (
      <AbsoluteFill key={i} style={{transformOrigin: '50% 50%', transform: `translate(${dx}px, ${dy}px) scale(${z}) rotate(${cam.rot ?? 0}deg)`}}>
        {child}
      </AbsoluteFill>
    );
  };

  return (
    <AbsoluteFill style={{overflow: 'hidden', backgroundColor: '#111'}}>
      {shot.layers.map((l, i) => {
        const seed = `${shot.id}:${index}:${i}`;
        const show = (l as {show?: [number, number]}).show;
        if (show && (t < show[0] || t >= show[1])) return null;
        switch (l.kind) {
          case 'bg': return wrap(l, i, <div style={{position: 'absolute', inset: 0, opacity: l.fade && show ? Math.min(1, (t - show[0]) / l.fade) : 1}}><Bg l={l} /></div>);
          case 'actor':
          case 'prop': return wrap(l, i, <Actor l={l} t={t} step={step} seed={seed} />);
          case 'sprites': return wrap(l, i, <Sprites l={l} t={t} seed={seed} />);
          case 'glow': return wrap(l, i, <Glow l={l} t={t} />);
          case 'backdrop': return <AbsoluteFill key={i}><Backdrop l={l} t={t} /></AbsoluteFill>;
          case 'video': return <AbsoluteFill key={i}><VideoPanel l={l} t={t} /></AbsoluteFill>;
          case 'turntable': return wrap(l, i, <Turntable l={l} t={t} />);
          case 'text': return <AbsoluteFill key={i}><TextView l={l} t={t} /></AbsoluteFill>;
          default: return null;
        }
      })}
    </AbsoluteFill>
  );
};

export {keyed};
