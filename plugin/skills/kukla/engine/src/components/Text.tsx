import React from 'react';
import {useScene} from '../ctx';
import {ease} from '../lib';
import type {TextLayer} from '../types';

/** Hand-lettered message: words pop in one by one (on the film's stepping), highlights in an accent colour. */
export const TextView: React.FC<{l: TextLayer; t: number}> = ({l, t}) => {
  const {W, H} = useScene();
  const short = Math.min(W, H);
  const wps = l.wps ?? 4.5;
  let y = l.y * H;
  return (
    <>
      {l.lines.map((line, li) => {
        const fs = (line.size ?? 0.062) * short;
        const words = line.text.split(' ');
        const top = y;
        y += fs * (l.lineGap ?? 1.28);
        return (
          <div key={li} style={{position: 'absolute', left: ((l.x ?? 0.5) - (l.width ?? 0.88) / 2) * W, width: (l.width ?? 0.88) * W, top,
            textAlign: l.align ?? 'center', fontFamily: `'${l.font ?? 'Comic Relief AZ'}', 'Comic Sans MS', cursive`, fontWeight: l.weight ?? 700,
            fontSize: fs, lineHeight: 1.1, color: line.color ?? l.color ?? '#1d2340', whiteSpace: 'nowrap',
            textShadow: l.glow ? `0 0 ${fs * 0.35}px ${l.glow}, 0 ${fs * 0.06}px ${fs * 0.12}px #0009` : undefined,
            opacity: l.out !== undefined ? Math.max(0, Math.min(1, (l.out - t) / 0.25)) : 1}}>
            {words.map((w, wi) => {
              const t0 = line.t + wi / wps;
              const u = Math.max(0, Math.min(1, (t - t0) / 0.28));
              const k = ease('settle', u);
              const hl = (line.highlight ?? []).some((h) => w.toLowerCase().includes(h.toLowerCase()));
              return (
                <span key={wi} style={{display: 'inline-block', marginRight: fs * 0.28, opacity: u > 0 ? Math.min(1, u * 2.5) : 0,
                  transform: `translateY(${(1 - k) * fs * 0.35}px) scale(${0.7 + 0.3 * k}) rotate(${(1 - k) * (wi % 2 ? 4 : -4)}deg)`,
                  color: hl ? line.accent ?? '#2f6fd6' : undefined,
                  ...(line.chip ? {background: line.chip, padding: `${fs * 0.12}px ${fs * 0.3}px`, borderRadius: fs * 0.3, marginRight: fs * 0.18} : {})}}>{w}</span>
              );
            })}
          </div>
        );
      })}
    </>
  );
};
