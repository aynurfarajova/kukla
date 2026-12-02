import React from 'react';
import {CalculateMetadataFunction, Composition, staticFile} from 'remotion';
import {Film, FilmProps} from './Film';
import {timeline} from './lib';
import type {Scene} from './types';

const calc: CalculateMetadataFunction<FilmProps> = async ({props}) => {
  const res = await fetch(staticFile(`${props.film}/scene.json`));
  const scene = (await res.json()) as Scene;
  const fps = scene.film.fps ?? 24;
  return {
    durationInFrames: Math.max(1, Math.round(timeline(scene).total * fps)),
    fps,
    width: scene.film.width,
    height: scene.film.height,
    props: {...props, scene},
  };
};

export const Root: React.FC = () => (
  <Composition id="Film" component={Film} durationInFrames={240} fps={24} width={1920} height={1080}
    defaultProps={{film: 'demo'} as FilmProps} calculateMetadata={calc} />
);
