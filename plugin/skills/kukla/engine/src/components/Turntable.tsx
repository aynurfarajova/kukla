import React from 'react';
import {Img} from 'remotion';
import {src, useScene} from '../ctx';
import {keyed} from '../lib';
import type {TurntableAsset, TurntableLayer} from '../types';

const wrap = (a: number, m: number) => ((a % m) + m) % m;

/**
 * A puppet spinning on a little turntable — made from two photos (front, back) and code, no 3D model.
 * The angle is stop-motion time (held on twos), so the spin reads as hand-turned frame by frame.
 * Between two views the puppet narrows (cos of the angle to the nearest view), like a real body turning
 * edge-on, then the next drawing replaces it. A 3/4 pair gives four views (two mirrored), a front/back pair two.
 */
export const Turntable: React.FC<{l: TurntableLayer; t: number}> = ({l, t}) => {
  const {scene, film, W, H} = useScene();
  const a = scene.assets[l.asset] as TurntableAsset;
  if (!a || a.type !== 'turntable') return null;
  const x = keyed(l.track, 'x', t, l.x) * W;
  const y = keyed(l.track, 'y', t, l.y) * H;
  const h = keyed(l.track, 'h', t, l.h) * H;
  const pop = keyed(l.track, 'sy', t, 1);
  const op = keyed(l.track, 'o', t, 1);

  const n = a.views.length;
  const span = 360 / n;
  const theta = (l.start ?? 0) + (l.dir ?? 1) * (l.speed ?? 150) * Math.max(0, t - (l.from ?? 0));
  const th = wrap(theta, 360);
  const idx = Math.floor(wrap(th + span / 2, 360) / span) % n;
  let d = th - idx * span;
  if (d > 180) d -= 360;
  if (d < -180) d += 360;
  const u = Math.min(1, Math.abs(d) / (span / 2));
  const dip = a.dips[d >= 0 ? idx : (idx - 1 + n) % n] ?? 0.5;
  const sx = dip + (1 - dip) * Math.cos((u * Math.PI) / 2);
  const view = a.views[idx];
  const light = 0.92 + 0.1 * Math.cos((th * Math.PI) / 180 - 0.6);   // key light from the front-left

  const scale = h / a.ref_h;
  const bw = a.size[0] * scale, bh = a.size[1] * scale;
  const ax = a.anchor[0] * scale, ay = a.anchor[1] * scale;

  const pf = l.platform === false ? null : {color: '#1d2233', rim: '#3a4363', glow: '#7c5cff', ...(l.platform ?? {})};
  const rx = h * (l.platform && l.platform.rx ? l.platform.rx : 0.46), ry = rx * 0.24;
  const dots = [];
  if (pf) {
    for (let k = 0; k < 16; k++) {
      const ph = ((theta + k * 22.5) * Math.PI) / 180;
      const front = Math.cos(ph);
      dots.push(<circle key={k} cx={rx + rx * 0.84 * Math.sin(ph)} cy={ry * 1.2 + ry * 0.84 * front} r={Math.max(1.2, rx * 0.022)}
        fill={pf.glow} opacity={0.25 + 0.55 * (front + 1) / 2} />);
    }
  }
  return (
    <div style={{position: 'absolute', left: 0, top: 0, width: W, height: H, opacity: op}}>
      {pf && (
        <svg width={rx * 2} height={ry * 3.2} style={{position: 'absolute', left: x - rx, top: y - ry * 1.2, overflow: 'visible', transform: `scaleY(${pop})`, transformOrigin: '50% 37%'}}>
          <defs>
            <radialGradient id={`pg${l.asset}`} cx="50%" cy="40%" r="60%">
              <stop offset="0%" stopColor={pf.rim} />
              <stop offset="100%" stopColor={pf.color} />
            </radialGradient>
          </defs>
          <ellipse cx={rx} cy={ry * 1.2 + ry * 0.22} rx={rx * 1.12} ry={ry * 1.35} fill={pf.glow} opacity={0.18} style={{filter: `blur(${rx * 0.08}px)`}} />
          <ellipse cx={rx} cy={ry * 1.42} rx={rx} ry={ry} fill="#0b0d14" />
          <ellipse cx={rx} cy={ry * 1.2} rx={rx} ry={ry} fill={`url(#pg${l.asset})`} stroke={pf.glow} strokeOpacity={0.55} strokeWidth={Math.max(1, rx * 0.012)} />
          {dots}
          <ellipse cx={rx} cy={ry * 1.2} rx={rx * 0.42} ry={ry * 0.42} fill="#000" opacity={0.28} style={{filter: `blur(${rx * 0.05}px)`}} />
        </svg>
      )}
      <div style={{position: 'absolute', left: x - ax, top: y - ay, width: bw, height: bh, transformOrigin: `${ax}px ${ay}px`,
        transform: `scale(${sx * (view.mirror ? -1 : 1)}, ${pop})`, filter: `brightness(${light.toFixed(3)})`}}>
        <Img src={src(film, `${a.dir}/${view.img}`)} style={{width: '100%', height: '100%'}} />
      </div>
    </div>
  );
};
