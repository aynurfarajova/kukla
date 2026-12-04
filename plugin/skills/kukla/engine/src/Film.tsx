import React, {useEffect, useState} from 'react';
import {AbsoluteFill, Html5Audio, Sequence, continueRender, delayRender, useVideoConfig} from 'remotion';
import {Provider, src} from './ctx';
import {timeline} from './lib';
import type {Scene} from './types';
import {ShotView} from './components/Shot';
import {BlobWipe, Captions, Dissolve, EndCard, GradeLayer} from './components/Overlays';

export type FilmProps = {film: string; scene?: Scene};

/** Load the film's own fonts (scene.fonts) before the first frame is captured. */
const useFonts = (film: string, scene?: Scene) => {
  const [handle] = useState(() => (scene?.fonts?.length ? delayRender('fonts') : null));
  useEffect(() => {
    if (!scene?.fonts?.length || handle === null) return;
    Promise.all(scene.fonts.map((f) => new FontFace(f.family, `url(${src(film, f.src)})`, {weight: String(f.weight ?? 700)}).load()
      .then((ff) => (document.fonts as unknown as {add: (x: FontFace) => void}).add(ff))))
      .then(() => continueRender(handle)).catch((e) => { console.error(e); continueRender(handle); });
  }, [film, scene, handle]);
};

export const Film: React.FC<FilmProps> = ({film, scene}) => {
  const {fps, width, height} = useVideoConfig();
  useFonts(film, scene);
  if (!scene) return <AbsoluteFill style={{background: '#000'}} />;
  const tl = timeline(scene);
  const on = scene.film.on ?? 2;
  const f = (s: number) => Math.round(s * fps);
  const grade = scene.grade;
  return (
    <Provider value={{scene, film, W: width, H: height, fps, on}}>
      <AbsoluteFill style={{background: '#000'}}>
        {tl.shots.map((p) => {
          const shot = scene.shots[p.shot];
          const g = {...(grade ?? {tint: '#000000', tint_amount: 0, vignette: 0, grain: 0, bloom: 0}), ...(shot.grade ?? {})};
          const body = (
            <AbsoluteFill>
              <ShotView shot={shot} index={p.shot} />
              <GradeLayer g={g} />
            </AbsoluteFill>
          );
          const tr = shot.in;
          let node: React.ReactNode = body;
          if (p.shot > 0 && tr?.kind === 'blob_wipe') node = <BlobWipe tr={tr}>{body}</BlobWipe>;
          else if (p.shot > 0 && tr?.kind === 'dissolve') node = <Dissolve tr={tr}>{body}</Dissolve>;
          return (
            // the last shot keeps running under the end card's fade-in
            <Sequence key={shot.id} from={f(p.start)} durationInFrames={f(p.dur + (p.shot === scene.shots.length - 1 && scene.end_card ? 0.5 : 0))} name={shot.id}>
              {node}
            </Sequence>
          );
        })}
        {scene.loop && scene.shots.length > 1 && (
          // seamless loop: the opening shot dissolves back in over the last half second
          <Sequence from={f(tl.endCardStart - 0.5)} durationInFrames={f(0.5)} name="loop">
            <Dissolve tr={{kind: 'dissolve', dur: 0.5}}>
              <AbsoluteFill><ShotView shot={scene.shots[0]} index={0} /><GradeLayer g={{...(grade ?? {tint: '#000000', tint_amount: 0, vignette: 0, grain: 0, bloom: 0})}} /></AbsoluteFill>
            </Dissolve>
          </Sequence>
        )}
        <Sequence from={0} durationInFrames={f(tl.endCardStart)} name="captions"><Captions /></Sequence>
        {scene.end_card && (
          <Sequence from={f(tl.endCardStart)} durationInFrames={f(scene.end_card.dur)} name="end card"><EndCard /></Sequence>
        )}
        {scene.audio?.mix && <Html5Audio src={src(film, scene.audio.mix)} />}
      </AbsoluteFill>
    </Provider>
  );
};
