import React from 'react';
import {AbsoluteFill, Img, interpolate, useCurrentFrame} from 'remotion';
import {src, useScene} from '../ctx';
import {ease, noise1, stepped, hexToRgb} from '../lib';
import type {Grade, Transition} from '../types';

/** Organic blob outline (closed SVG path) around (cx, cy), radius r, wobbling over time. */
const blobPath = (cx: number, cy: number, r: number, t: number, seed: number) => {
  const n = 96;
  const pts: string[] = [];
  for (let i = 0; i < n; i++) {
    const ang = (i / n) * Math.PI * 2;
    const k = 1 + 0.07 * noise1(ang * 2.2 + t * 0.9, seed) + 0.045 * noise1(ang * 6.5 - t * 1.3, seed + 1) + 0.02 * noise1(ang * 15, seed + 2);
    pts.push(`${(cx + Math.cos(ang) * r * k).toFixed(1)},${(cy + Math.sin(ang) * r * k).toFixed(1)}`);
  }
  return `M${pts.join('L')}Z`;
};

const corner = (from: string | undefined, W: number, H: number): [number, number] => {
  switch (from) {
    case 'tr': return [W * 1.05, -H * 0.05];
    case 'bl': return [-W * 0.05, H * 1.05];
    case 'br': return [W * 1.05, H * 1.05];
    case 'l': return [-W * 0.1, H * 0.5];
    case 'r': return [W * 1.1, H * 0.5];
    default: return [-W * 0.05, -H * 0.05];
  }
};

/** Material wipe: a generated texture (wool, paper, clay) floods in as a soft organic blob, then pulls away. */
export const BlobWipe: React.FC<{tr: Transition; children: React.ReactNode}> = ({tr, children}) => {
  const {scene, film, W, H, fps, on} = useScene();
  const frame = stepped(useCurrentFrame(), on);
  const d = (tr.dur ?? 0.6) * fps;
  const u = frame / d;
  if (u >= 1) return <>{children}</>;
  const diag = Math.hypot(W, H);
  const a = tr.asset ? scene.assets[tr.asset] : undefined;
  const tex = a && a.type === 'image' ? src(film, a.src) : undefined;
  const t = frame / fps;
  let path: string;
  if (u < 0.5) {
    const g = ease('inOut', u / 0.5);
    const [cx, cy] = corner(tr.from, W, H);
    path = blobPath(cx, cy, g * diag * 1.18, t, 21);
  } else {
    const g = 1 - ease('inOut', (u - 0.5) / 0.5);
    const [ox, oy] = corner(tr.from === 'tl' || !tr.from ? 'br' : tr.from === 'l' ? 'r' : 'tl', W, H);
    path = blobPath(ox, oy, g * diag * 1.18, t, 33);
  }
  const id = `wipe${Math.round(u * 1000)}`;
  return (
    <AbsoluteFill>
      {u >= 0.5 ? children : null}
      <AbsoluteFill>
        <svg width={W} height={H} style={{position: 'absolute', inset: 0}}>
          <defs>
            <clipPath id={id}><path d={path} /></clipPath>
            <filter id={`${id}f`} x="-10%" y="-10%" width="120%" height="120%">
              <feDropShadow dx="0" dy={H * 0.006} stdDeviation={H * 0.01} floodColor="#000" floodOpacity="0.35" />
            </filter>
          </defs>
          <g filter={`url(#${id}f)`}>
            {tex
              ? <image href={tex} x={-W * 0.03} y={-H * 0.03} width={W * 1.06} height={H * 1.06} preserveAspectRatio="xMidYMid slice" clipPath={`url(#${id})`}
                  transform={`translate(${-W * 0.01 * u} 0)`} />
              : <path d={path} fill="#f4f1ea" />}
          </g>
        </svg>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

export const Dissolve: React.FC<{tr: Transition; children: React.ReactNode}> = ({tr, children}) => {
  const {fps} = useScene();
  const frame = useCurrentFrame();
  const o = interpolate(frame, [0, (tr.dur ?? 0.5) * fps], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return <AbsoluteFill style={{opacity: o}}>{children}</AbsoluteFill>;
};

/** Film finish: colour tint, vignette and per-drawing grain (changes on `on`s like real film stock). */
export const GradeLayer: React.FC<{g: Grade}> = ({g}) => {
  const {W, H, on} = useScene();
  const frame = stepped(useCurrentFrame(), on);
  const [r, gg, b] = hexToRgb(g.tint);
  const seed = Math.floor(frame / on) % 97;
  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      {g.tint_amount > 0 && <AbsoluteFill style={{background: `rgb(${r},${gg},${b})`, mixBlendMode: 'soft-light', opacity: g.tint_amount * 4}} />}
      {g.vignette > 0 && <AbsoluteFill style={{background: `radial-gradient(ellipse 75% 70% at 50% 48%, rgba(0,0,0,0) 55%, rgba(0,0,0,${g.vignette}) 100%)`}} />}
      {g.grain > 0 && (
        <svg width={W} height={H} style={{position: 'absolute', inset: 0, opacity: g.grain * 4, mixBlendMode: 'overlay'}}>
          <filter id={`gr${seed}`}><feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves="2" seed={seed} /><feColorMatrix type="saturate" values="0" /></filter>
          <rect width="100%" height="100%" filter={`url(#gr${seed})`} />
        </svg>
      )}
    </AbsoluteFill>
  );
};

export const Captions: React.FC = () => {
  const {scene, W, H, fps} = useScene();
  const frame = useCurrentFrame();
  const t = frame / fps;
  const st = scene.caption_style ?? {font: 'Montserrat', weight: 800, size: 0.045, color: '#fff8ee', stroke: '#1b2238'};
  const cur = (scene.captions ?? []).find((c) => t >= c.t0 && t < c.t1);
  if (!cur) return null;
  const safeBottom = scene.film.safe === 'reels' ? 0.24 : 0.08;
  const y = cur.y ?? 1 - safeBottom;
  const fadeIn = Math.min(1, (t - cur.t0) / 0.18), fadeOut = Math.min(1, (cur.t1 - t) / 0.18);
  const fs = st.size * Math.min(W, H) * (H > W ? 1.25 : 1);
  return (
    <div style={{position: 'absolute', left: W * 0.08, width: W * (scene.film.safe === 'reels' ? 0.76 : 0.84), top: y * H, transform: 'translateY(-100%)',
      textAlign: 'center', whiteSpace: 'pre-line', fontFamily: `${st.font}, 'DejaVu Sans', sans-serif`, fontWeight: st.weight, fontSize: fs, lineHeight: 1.18,
      color: st.color, WebkitTextStroke: `${fs * 0.09}px ${st.stroke}`, paintOrder: 'stroke fill', opacity: Math.min(fadeIn, fadeOut),
      textShadow: `0 ${fs * 0.06}px ${fs * 0.2}px rgba(0,0,0,0.35)`}}>
      {cur.text}
    </div>
  );
};

export const EndCard: React.FC = () => {
  const {scene, film, W, H, fps} = useScene();
  const frame = useCurrentFrame();
  const ec = scene.end_card!;
  const t = frame / fps;
  const k = ease('out', t / 0.6);
  const short = Math.min(W, H);
  return (
    <AbsoluteFill style={{background: ec.bg ?? '#f6f1e7', alignItems: 'center', justifyContent: 'center', opacity: Math.min(1, t / 0.35)}}>
      {ec.logo && <Img src={src(film, ec.logo)} style={{width: short * (H > W ? 0.62 : 0.4), transform: `translateY(${(1 - k) * 20}px)`, opacity: k}} />}
      {ec.title && <div style={{marginTop: short * 0.04, fontFamily: "Montserrat, 'DejaVu Sans', sans-serif", fontWeight: 800, fontSize: short * 0.052, color: ec.color ?? '#1d2340'}}>{ec.title}</div>}
      {ec.motto && <div style={{marginTop: short * 0.03, fontFamily: "Montserrat, 'DejaVu Sans', sans-serif", fontWeight: 600, fontSize: short * (H > W ? 0.039 : 0.034), maxWidth: W * 0.84, textAlign: 'center',
        color: ec.accent ?? '#2f5bd3', opacity: ease('out', (t - 0.35) / 0.6), letterSpacing: 0.5}}>{ec.motto}</div>}
    </AbsoluteFill>
  );
};
