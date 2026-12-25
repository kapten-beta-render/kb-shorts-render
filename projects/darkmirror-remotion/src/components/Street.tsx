import React from 'react';
import {T} from '../theme';

const rnd = (n: number) => {
  const x = Math.sin(n * 127.1 + 311.7) * 43758.5453;
  return x - Math.floor(x);
};

export const WORLD_W = 3000;
export const GROUND_Y = 1560;

type B = {x: number; w: number; top: number; cols: number; rows: number; tint: string};

const FAR: B[] = Array.from({length: 22}, (_, i) => {
  const w = 150 + rnd(i) * 130;
  return {x: -150 + i * 148 + rnd(i + 9) * 40, w, top: 1150 - rnd(i + 3) * 110, cols: 3, rows: 5, tint: T.col.far};
});

const MID: B[] = [
  {x: -160, w: 250, top: 980, cols: 4, rows: 6, tint: T.col.mid},
  {x: 130, w: 210, top: 1080, cols: 3, rows: 4, tint: T.col.mid},
  {x: 380, w: 300, top: 900, cols: 5, rows: 8, tint: T.col.mid},
  {x: 720, w: 240, top: 1120, cols: 4, rows: 4, tint: T.col.mid},
  {x: 1000, w: 270, top: 1020, cols: 4, rows: 6, tint: T.col.mid},
  {x: 1460, w: 220, top: 1140, cols: 3, rows: 3, tint: T.col.mid},
  {x: 1720, w: 300, top: 930, cols: 5, rows: 8, tint: T.col.mid},
  {x: 2060, w: 250, top: 1060, cols: 4, rows: 5, tint: T.col.mid},
  {x: 2350, w: 320, top: 990, cols: 5, rows: 7, tint: T.col.mid},
  {x: 2700, w: 260, top: 1100, cols: 4, rows: 4, tint: T.col.mid},
];

const Windows: React.FC<{b: B; seed: number; lit: number}> = ({b, seed, lit}) => (
  <>
    {Array.from({length: b.rows * b.cols}, (_, k) => {
      const c = k % b.cols;
      const r = Math.floor(k / b.cols);
      const padX = 26;
      const cw = (b.w - padX * 2) / b.cols;
      const padY = 40;
      const ch = (GROUND_Y - b.top - padY - 30) / b.rows;
      const on = rnd(seed + k * 7.3) > 1 - lit;
      return <div key={k} style={{position: 'absolute', left: padX + c * cw + 8, top: padY + r * ch,
        width: Math.max(10, cw - 22), height: Math.min(26, ch - 14),
        background: on ? 'rgba(240,206,146,0.62)' : 'rgba(126,150,180,0.14)',
        boxShadow: on ? '0 0 18px 4px rgba(240,206,146,0.20)' : 'none'}} />;
    })}
  </>
);

export const FarLayer: React.FC = () => (
  <div style={{position: 'absolute', inset: 0, opacity: 0.55}}>
    {FAR.map((b, i) => (
      <div key={i} style={{position: 'absolute', left: b.x, top: b.top, width: b.w, height: GROUND_Y - b.top,
        background: b.tint, borderRadius: '3px 3px 0 0'}}>
        <Windows b={b} seed={i * 13} lit={0.10} />
      </div>
    ))}
  </div>
);

export const MidLayer: React.FC<{doorOpen?: number}> = ({doorOpen = 0}) => (
  <div style={{position: 'absolute', inset: 0}}>
    {MID.map((b, i) => (
      <div key={i} style={{position: 'absolute', left: b.x, top: b.top, width: b.w, height: GROUND_Y - b.top,
        background: b.tint}}>
        <div style={{position: 'absolute', inset: 0, boxShadow: 'inset 0 -50px 70px rgba(0,0,0,0.5)'}} />
        <div style={{position: 'absolute', left: 0, top: 0, width: '100%', height: 10, background: 'rgba(150,172,196,0.13)'}} />
        <div style={{position: 'absolute', left: 0, top: 0, width: 5, height: '100%', background: 'rgba(150,172,196,0.10)'}} />
        <div style={{position: 'absolute', right: 0, top: 0, width: 4, height: '100%', background: 'rgba(0,0,0,0.35)'}} />
        <Windows b={b} seed={i * 31} lit={0.16} />
        {/* balconies + dishes */}
        {Array.from({length: 3}, (_, j) => (
          <div key={'bal' + j} style={{position: 'absolute', left: b.x + 20, top: b.top + 120 + j * 130,
            width: b.w - 40, height: 8, background: 'rgba(10,14,20,0.85)'}} />
        ))}
        <div style={{position: 'absolute', left: b.x + b.w * 0.7, top: b.top - 26, width: 46, height: 26,
          borderRadius: '50% 50% 0 0', border: '4px solid rgba(120,140,165,0.35)'}} />
      </div>
    ))}
    <Door doorOpen={doorOpen} />
  </div>
);

export const DOOR_X = 1290;
export const DOOR_W = 160;
export const DOOR_H = 350;

const Door: React.FC<{doorOpen: number}> = ({doorOpen}) => {
  const openW = DOOR_W * 0.86 * doorOpen;
  return (
    <div style={{position: 'absolute', left: DOOR_X, top: GROUND_Y - DOOR_H, width: DOOR_W, height: DOOR_H}}>
      {/* frame */}
      <div style={{position: 'absolute', inset: 0, background: '#0a0f16', border: '3px solid rgba(150,170,190,0.20)'}} />
      {/* warm interior revealed */}
      <div style={{position: 'absolute', left: 0, top: 0, width: openW, height: '100%',
        background: `linear-gradient(90deg, rgba(247,206,138,${0.95 * doorOpen}) 0%, rgba(180,120,58,${0.75 * doorOpen}) 100%)`}} />
      {/* door leaf */}
      <div style={{position: 'absolute', left: openW, top: 0, width: DOOR_W - openW, height: '100%',
        background: '#0d141c', borderLeft: '2px solid rgba(160,180,200,0.22)'}}>
        <div style={{position: 'absolute', right: 18, top: '50%', width: 10, height: 10, borderRadius: '50%', background: 'rgba(210,220,235,0.5)'}} />
      </div>
      {/* light pool */}
      <div style={{position: 'absolute', left: -180, top: DOOR_H - 10, width: DOOR_W + 360, height: 260,
        background: `radial-gradient(ellipse at 50% 0%, rgba(247,206,138,${0.42 * doorOpen}) 0%, rgba(247,206,138,0) 70%)`}} />
    </div>
  );
};

export const Awning: React.FC = () => (
  <div style={{position: 'absolute', left: DOOR_X - 90, top: GROUND_Y - DOOR_H - 66, width: DOOR_W + 180, height: 46,
    background: T.col.awning, transform: 'perspective(400px) rotateX(28deg)', boxShadow: '0 18px 40px rgba(0,0,0,0.5)'}} />
);

export const Lamp: React.FC<{glow?: number}> = ({glow = 1}) => (
  <>
    <div style={{position: 'absolute', left: DOOR_X + DOOR_W / 2 - 14, top: GROUND_Y - DOOR_H - 34, width: 28, height: 28,
      borderRadius: '50%', background: T.col.lamp, boxShadow: `0 0 40px 18px rgba(242,196,125,${0.55 * glow})`}} />
    <div style={{position: 'absolute', left: DOOR_X - 260, top: GROUND_Y - DOOR_H - 60, width: DOOR_W + 520, height: 600,
      background: `radial-gradient(ellipse at 50% 0%, rgba(242,196,125,${0.20 * glow}) 0%, rgba(242,196,125,0) 68%)`}} />
  </>
);

export const Ground: React.FC<{doorOpen?: number}> = ({doorOpen = 0}) => (
  <div style={{position: 'absolute', left: -200, top: GROUND_Y, width: WORLD_W + 400, height: 360, background: T.col.ground}}>
    <div style={{position: 'absolute', inset: 0, background: `linear-gradient(180deg, ${T.col.groundLit} 0%, #070a0e 100%)`}} />
    {/* kerb */}
    <div style={{position: 'absolute', left: 0, top: 0, width: '100%', height: 5, background: 'rgba(150,170,190,0.22)'}} />
    {/* cobbles */}
    {Array.from({length: 190}, (_, i) => {
      const x = rnd(i * 3.1) * (WORLD_W + 400);
      const y = 24 + rnd(i * 7.7) * 300;
      const w = 22 + rnd(i * 11.3) * 34;
      return <div key={i} style={{position: 'absolute', left: x, top: y, width: w, height: 5,
        background: 'rgba(168,190,214,0.26)', borderRadius: 2}} />;
    })}
    {/* gravel */}
    {Array.from({length: 120}, (_, i) => (
      <div key={'g' + i} style={{position: 'absolute', left: rnd(i * 5.7) * (WORLD_W + 400), top: 18 + rnd(i * 9.1) * 320,
        width: 5, height: 5, borderRadius: '50%', background: 'rgba(186,204,224,0.20)'}} />
    ))}
    {/* drain */}
    <div style={{position: 'absolute', left: DOOR_X + 520, top: 150, width: 96, height: 46, background: '#05080b',
      border: '2px solid rgba(140,160,180,0.18)'}}>
      {Array.from({length: 6}, (_, i) => <div key={i} style={{position: 'absolute', left: 8 + i * 14, top: 6, width: 3, height: 34, background: 'rgba(150,170,190,0.30)'}} />)}
    </div>
    {/* puddle */}
    <div style={{position: 'absolute', left: DOOR_X - 40, top: 120, width: 520, height: 130, borderRadius: '50%',
      background: `radial-gradient(ellipse at 50% 40%, rgba(242,196,125,${0.13 + 0.22 * doorOpen}) 0%, rgba(120,150,180,0.05) 55%, rgba(0,0,0,0) 78%)`,
      filter: 'blur(2px)'}} />
  </div>
);

export const NearLayer: React.FC = () => (
  <>
    <div style={{position: 'absolute', left: 120, top: GROUND_Y - 210, width: 210, height: 210, background: T.col.near}} />
    <div style={{position: 'absolute', left: 120, top: GROUND_Y - 210, width: 210, height: 6, background: 'rgba(120,140,165,0.16)'}} />
    <div style={{position: 'absolute', left: 2380, top: GROUND_Y - 150, width: 170, height: 150, background: T.col.near}} />
    <div style={{position: 'absolute', left: 2380, top: GROUND_Y - 150, width: 170, height: 6, background: 'rgba(120,140,165,0.16)'}} />
  </>
);

export const StreetLamp: React.FC<{x: number}> = ({x}) => (
  <>
    <div style={{position: 'absolute', left: x, top: GROUND_Y - 620, width: 10, height: 620, background: '#070b10'}} />
    <div style={{position: 'absolute', left: x - 46, top: GROUND_Y - 640, width: 100, height: 10, background: '#070b10', borderRadius: 6}} />
    <div style={{position: 'absolute', left: x - 34, top: GROUND_Y - 632, width: 34, height: 14, borderRadius: 6,
      background: 'rgba(242,196,125,0.75)', boxShadow: '0 0 46px 16px rgba(242,196,125,0.20)'}} />
  </>
);
