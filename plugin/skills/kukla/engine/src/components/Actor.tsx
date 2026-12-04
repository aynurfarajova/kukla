import React from 'react';
import {Img} from 'remotion';
import {src, useScene} from '../ctx';
import {keyed, noise1, rnd} from '../lib';
import type {ActorLayer, CellsAsset, PropLayer, RigAsset, ImageAsset, RigMotion} from '../types';

const rigAngle = (m: RigMotion | undefined, t: number): number => {
  if (!m) return 0;
  let a = 0;
  if (m.wave) {
    const [amp, freq, phase] = m.wave;
    a += amp * Math.sin(2 * Math.PI * (freq * t + phase));
  }
  if (m.keys && m.keys.length) a += keyed(m.keys.map((k) => ({t: k.t, a: k.a, ease: k.ease})), 'a', t, 0);
  return a;
};

const cellAt = (l: ActorLayer, t: number): number => {
  if (l.cycle) {
    const {cells, fps, from = 0, to = 1e9} = l.cycle;
    if (t >= from && t < to) return cells[Math.floor((t - from) * fps) % cells.length];
  }
  if (Array.isArray(l.cells) && l.cells.length) {
    let c = l.cells[0].cell;
    for (const k of l.cells) if (t >= k.t) c = k.cell;
    return c;
  }
  return 0;
};

/** One puppet: replacement cells or a hybrid rig, anchored by its foot on the ground point (x, y). */
export const Actor: React.FC<{l: ActorLayer | PropLayer; t: number; step: number; seed: string}> = ({l, t, step, seed}) => {
  const {scene, film, W, H} = useScene();
  const a = scene.assets[l.asset];
  const x = keyed(l.track, 'x', t, l.x) * W;
  const y = keyed(l.track, 'y', t, l.y) * H;
  const h = keyed(l.track, 'h', t, l.h) * H;
  const rot = keyed(l.track, 'rot', t, l.rot ?? 0);
  const popX = keyed(l.track, 'sx', t, 1);   // extra scale channels: pop-ups, squash on landings
  const popY = keyed(l.track, 'sy', t, 1);
  const isActor = l.kind === 'actor';
  const al = l as ActorLayer;
  const flip = isActor && al.flip ? -1 : 1;

  // idle life: breathing squash about the feet, and a tiny per-drawing "boil" like hand-animated puppets
  const breathe = isActor ? al.idle?.breathe ?? scene.film.breathe ?? 0 : 0;
  const sway = isActor ? al.idle?.sway ?? 0 : 0;
  const ph = rnd(seed) * 6.28;
  const sy = 1 + breathe * Math.sin(ph + (2 * Math.PI * t) / 3.1);
  const sx = 1 - breathe * 0.45 * Math.sin(ph + (2 * Math.PI * t) / 3.1);
  const swayDeg = sway * noise1(t * 0.35, 7);
  const boil = scene.film.boil_px ?? 0;
  const bx = boil ? (rnd(`${seed}bx${step}`) - 0.5) * 2 * boil : 0;
  const by = boil ? (rnd(`${seed}by${step}`) - 0.5) * 2 * boil : 0;

  let inner: React.ReactNode = null;
  let boxW = 0, boxH = 0, ax = 0, ay = 0, scale = 1;

  if (a.type === 'cells') {
    const ca = a as CellsAsset;
    const idx = Math.min(ca.cells.length - 1, cellAt(al, t));
    scale = h / ca.ref_h;
    [boxW, boxH] = ca.size;
    [ax, ay] = ca.anchor;
    // all cells are pre-loaded and stacked; only the current one is visible (no flash on swap)
    inner = ca.cells.map((c, i) => (
      <Img key={c} src={src(film, `${ca.dir}/${c}`)} style={{position: 'absolute', left: 0, top: 0, width: boxW, height: boxH, opacity: i === idx ? 1 : 0}} />
    ));
  } else if (a.type === 'rig') {
    const ra = a as RigAsset;
    scale = h / ra.height;
    [boxW, boxH] = ra.size;
    [ax, ay] = ra.foot;
    const part = (p: RigAsset['parts'][number]) => {
      const ang = rigAngle(al.rig?.[p.id], t);
      return (
        <Img key={p.id} src={src(film, `${ra.dir}/${p.img}`)}
          style={{position: 'absolute', left: p.x, top: p.y, transformOrigin: `${p.pivot[0] - p.x}px ${p.pivot[1] - p.y}px`, transform: `rotate(${ang}deg)`}} />
      );
    };
    const ovs = Object.entries(ra.overlays ?? {}).map(([k, o]) => {
      const sch = al.overlays?.[k];
      const on = sch ? sch.times.some((s) => t >= s && t < s + sch.dur) : false;
      return <Img key={k} src={src(film, `${ra.dir}/${o.img}`)} style={{position: 'absolute', left: o.x, top: o.y, opacity: on ? 1 : 0}} />;
    });
    inner = (
      <>
        {ra.parts.filter((p) => p.z === 'back').map(part)}
        <Img src={src(film, `${ra.dir}/${ra.base}`)} style={{position: 'absolute', left: 0, top: 0}} />
        {ra.parts.filter((p) => p.z !== 'back').map(part)}
        {/* swap overlays (blink, mouth) sit on top: a part's fibre rim may carry a few pixels of the face */}
        {ovs}
      </>
    );
  } else if (a.type === 'image') {
    // a prop: anchor = bottom centre of the image, size from h
    const ia = a as ImageAsset & {size?: [number, number]};
    const [iw, ih] = ia.size ?? [1000, 1000];
    boxW = iw; boxH = ih; ax = iw / 2; ay = ih; scale = h / ih;
    inner = <Img src={src(film, ia.src)} style={{position: 'absolute', left: 0, top: 0, width: iw, height: ih}} />;
  }

  const sh = scene.shadow ?? {kind: 'contact', strength: 0.45, width: 0.75};
  const shadowOn = (l as ActorLayer).shadow !== false;
  const shW = h * 0.55 * (sh.width ?? 0.75) * Math.max(0.2, popY);
  const light = isActor ? al.light : undefined;
  const filter = [
    light?.brightness ? `brightness(${light.brightness})` : '',
    light?.warm ? `sepia(${Math.abs(light.warm) * 0.35}) saturate(${1 + light.warm * 0.3})` : '',
    light?.rim ? `drop-shadow(0 0 ${h * 0.012}px ${light.rim})` : '',
    sh.kind === 'drop' ? `drop-shadow(${(sh.offset?.[0] ?? 0.01) * H}px ${(sh.offset?.[1] ?? 0.015) * H}px ${(sh.blur ?? 0.01) * H}px rgba(0,0,0,${sh.strength}))` : '',
  ].filter(Boolean).join(' ');

  return (
    <>
      {shadowOn && sh.kind === 'contact' && (
        <div style={{position: 'absolute', left: x - shW / 2 + bx, top: y - shW * 0.09, width: shW, height: shW * 0.18, borderRadius: '50%',
          background: `radial-gradient(closest-side, rgba(10,12,25,${sh.strength}), rgba(10,12,25,0))`, filter: `blur(${h * 0.008}px)`}} />
      )}
      <div style={{position: 'absolute', left: x - ax + bx, top: y - ay + by, width: boxW, height: boxH,
        transformOrigin: `${ax}px ${ay}px`, transform: `scale(${scale * sx * popX * flip}, ${scale * sy * popY}) rotate(${rot + swayDeg}deg)`,
        filter: filter || undefined}}>
        <div style={{position: 'absolute', left: 0, top: 0, width: boxW, height: boxH, transformOrigin: `${ax}px ${ay}px`}}>{inner}</div>
      </div>
    </>
  );
};
