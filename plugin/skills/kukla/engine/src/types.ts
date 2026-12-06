export type Ease = 'linear' | 'in' | 'out' | 'inOut' | 'settle';

export type Key = {t: number; ease?: Ease; [k: string]: number | string | boolean | undefined};

export type CellsAsset = {type: 'cells'; dir: string; cells: string[]; size: [number, number]; anchor: [number, number]; ref_h: number};
export type RigPart = {id: string; img: string; x: number; y: number; pivot: [number, number]; z: 'front' | 'back'};
export type RigAsset = {
  type: 'rig'; dir: string; base: string; size: [number, number]; foot: [number, number]; height: number;
  parts: RigPart[]; overlays?: Record<string, {img: string; x: number; y: number}>;
};
export type ImageAsset = {type: 'image'; src: string; depth?: string};
export type SpritesAsset = {type: 'sprites'; dir: string; cells: string[]};
export type TurntableAsset = {type: 'turntable'; dir: string; views: {img: string; mirror?: boolean}[]; dips: number[]; size: [number, number]; anchor: [number, number]; ref_h: number; mode?: string};
export type Asset = CellsAsset | RigAsset | ImageAsset | SpritesAsset | TurntableAsset;

export type RigMotion = {wave?: [number, number, number]; keys?: {t: number; a: number; ease?: Ease}[]};

export type ActorLayer = {
  kind: 'actor'; asset: string; x: number; y: number; h: number; rot?: number; flip?: boolean; depth?: number;
  track?: Key[];
  cells?: {t: number; cell: number}[];
  cycle?: {cells: number[]; fps: number; from?: number; to?: number};
  rig?: Record<string, RigMotion>;
  overlays?: Record<string, {times: number[]; dur: number}>;
  idle?: {breathe?: number; sway?: number};
  shadow?: boolean | {strength?: number; width?: number};
  light?: {brightness?: number; warm?: number; rim?: string};
  extra?: boolean;
  show?: [number, number];
};
export type BgLayer = {kind: 'bg'; asset: string; depth?: number; overscan?: number; fit?: 'cover' | 'contain'; show?: [number, number]; fade?: number; focus?: number; color?: string};
export type PropLayer = {kind: 'prop'; asset: string; x: number; y: number; h: number; depth?: number; track?: Key[]; shadow?: boolean; rot?: number};
export type SpritesLayer = {
  kind: 'sprites'; asset?: string; count: number; motion: 'fall' | 'float' | 'drift'; speed: number;
  size: [number, number]; depth?: number; seed?: number; wind?: number; color?: string; opacity?: number;
  cycle_fps?: number; dir?: 1 | -1; band?: [number, number]; show?: [number, number];
};
export type GlowLayer = {kind: 'glow'; x: number; y: number; r: number; color: string; flicker?: number; depth?: number; strength?: number; track?: Key[]; show?: [number, number]};
export type TextLine = {text: string; t: number; color?: string; size?: number; highlight?: string[]; accent?: string; chip?: string; t1?: number};
export type TextLayer = {kind: 'text'; lines: TextLine[]; x?: number; y: number; font?: string; align?: 'center' | 'left'; wps?: number; width?: number; color?: string; lineGap?: number; depth?: number; show?: [number, number]; weight?: number; glow?: string; out?: number};
export type TurntableLayer = {
  kind: 'turntable'; asset: string; x: number; y: number; h: number; speed?: number; start?: number; dir?: 1 | -1; from?: number;
  platform?: false | {color?: string; rim?: string; glow?: string; rx?: number}; track?: Key[]; depth?: number; show?: [number, number];
};
export type BackdropLayer = {kind: 'backdrop'; colors?: [string, string]; glow?: string; grid?: number; cell?: number; drift?: number; show?: [number, number]};
export type VideoLayer = {kind: 'video'; src: string; x: number; y: number; w: number; h: number; start?: number; radius?: number; glow?: string; track?: Key[]; show?: [number, number]};
export type Layer = ActorLayer | BgLayer | PropLayer | SpritesLayer | GlowLayer | TextLayer | TurntableLayer | BackdropLayer | VideoLayer;

export type Cam = {x: number; y: number; zoom: number; rot?: number};
export type Transition = {kind: 'cut' | 'dissolve' | 'blob_wipe'; dur?: number; asset?: string; from?: 'tl' | 'tr' | 'bl' | 'br' | 'l' | 'r'};
export type Shot = {id: string; dur: number; layers: Layer[]; camera?: {from: Cam; to?: Cam; ease?: Ease}; in?: Transition; grade?: Partial<Grade>};

export type Grade = {tint: string; tint_amount: number; vignette: number; grain: number; bloom: number};
export type Caption = {t0: number; t1: number; text: string; y?: number};
export type Scene = {
  film: {name: string; fps: number; on: number; width: number; height: number; style: string; safe?: 'reels' | 'none'; camera_on?: number; boil_px?: number; breathe?: number};
  assets: Record<string, Asset>;
  shots: Shot[];
  grade?: Grade;
  shadow?: {kind: 'contact' | 'drop'; strength: number; width: number; offset?: [number, number]; blur?: number};
  captions?: Caption[];
  caption_style?: {font: string; weight: number; size: number; color: string; stroke: string};
  end_card?: {logo?: string; motto?: string; title?: string; dur: number; bg?: string; color?: string; accent?: string};
  audio?: {mix?: string};
  loop?: boolean;
  fonts?: {family: string; src: string; weight?: number}[];
};
