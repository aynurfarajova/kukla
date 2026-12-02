import React, {createContext, useContext} from 'react';
import {staticFile} from 'remotion';
import type {Scene} from './types';

export type Ctx = {scene: Scene; film: string; W: number; H: number; fps: number; on: number};
export const SceneCtx = createContext<Ctx | null>(null);
export const useScene = () => {
  const c = useContext(SceneCtx);
  if (!c) throw new Error('SceneCtx missing');
  return c;
};
/** Path of a film file as served by Remotion (the film folder sits inside --public-dir). */
export const src = (film: string, p: string) => staticFile(`${film}/${p}`.replace(/\/+/g, '/'));
export const Provider: React.FC<{value: Ctx; children: React.ReactNode}> = ({value, children}) => (
  <SceneCtx.Provider value={value}>{children}</SceneCtx.Provider>
);
