import React from 'react';
import {AbsoluteFill, useCurrentFrame, staticFile, Img} from 'remotion';
import {T} from '../theme';

export const Sky: React.FC<{glow?: number}> = ({glow = 1}) => (
  <AbsoluteFill style={{background: `linear-gradient(180deg, ${T.col.skyTop} 0%, ${T.col.skyBot} 62%, ${T.col.haze} 100%)`}} />
);

export const Moon: React.FC<{x: number; y: number; r: number; opacity?: number}> = ({x, y, r, opacity = 1}) => (
  <div style={{position: 'absolute', left: x - r * 2.6, top: y - r * 2.6, width: r * 5.2, height: r * 5.2, opacity}}>
    <div style={{position: 'absolute', inset: 0, borderRadius: '50%',
      background: `radial-gradient(circle, rgba(238,226,199,0.22) 0%, rgba(238,226,199,0.10) ${r / (r * 2.6) * 100}%, rgba(238,226,199,0) 72%)`}} />
    <div style={{position: 'absolute', left: r * 1.6, top: r * 1.6, width: r * 2, height: r * 2, borderRadius: '50%',
      background: 'radial-gradient(circle at 38% 34%, #f7efdb 0%, #e6d7b6 62%, #cfbd99 100%)',
      boxShadow: '0 0 120px 40px rgba(238,226,199,0.10)'}} />
  </div>
);

export const Grain: React.FC<{opacity?: number}> = ({opacity = 0.16}) => {
  const f = useCurrentFrame();
  const idx = Math.floor(f / 2) % 8;
  return (
    <AbsoluteFill style={{pointerEvents: 'none', mixBlendMode: 'overlay', opacity}}>
      <Img src={staticFile(`grain/g${idx}.png`)} style={{width: '100%', height: '100%', objectFit: 'cover'}} />
    </AbsoluteFill>
  );
};

export const Vignette: React.FC = () => (
  <AbsoluteFill style={{pointerEvents: 'none',
    background: 'radial-gradient(ellipse 78% 62% at 50% 46%, rgba(0,0,0,0) 42%, rgba(0,0,0,0.55) 82%, rgba(0,0,0,0.86) 100%)'}} />
);

export const Grade: React.FC = () => (
  <AbsoluteFill style={{pointerEvents: 'none', background: 'rgba(30,44,62,0.16)', mixBlendMode: 'soft-light'}} />
);
