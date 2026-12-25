import React from 'react';
import {useCurrentFrame, useVideoConfig, spring, interpolate} from 'remotion';
import {T} from '../theme';
import {CAPS, TAGLINE} from '../captions';

const Word: React.FC<{t: string; start: number; end: number; y: number; size: number; weight?: number}> = ({t, start, end, y, size, weight = 500}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const inS = spring({frame: f - start * fps, fps, config: T.spring.snap, durationInFrames: 14});
  const outS = interpolate(f, [end * fps - 8, end * fps], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const vis = Math.min(inS, outS);
  if (f < start * fps - 1 || f > end * fps + 2) return null;
  return (
    <div dir="rtl" lang="ar" style={{
      position: 'absolute', left: 0, right: 0, top: y,
      textAlign: 'center', color: T.col.text,
      fontFamily: T.font, fontSize: size, fontWeight: weight,
      letterSpacing: 0, lineHeight: 1.4,
      opacity: vis,
      transform: `translateY(${(1 - inS) * 26}px) scale(${0.94 + 0.06 * inS})`,
      textShadow: '0 0 22px rgba(0,0,0,0.95), 0 3px 14px rgba(0,0,0,0.9), 0 1px 3px rgba(0,0,0,0.8)',
    }}>{t}</div>
  );
};

export const Captions: React.FC<{y?: number; size?: number}> = ({y = 860, size = 74}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = f / fps;
  const active = CAPS.find((c) => t >= c.a && t <= c.b);
  const tag = t >= TAGLINE.a;
  return (
    <>
      {active ? <Word key={active.t + active.a} t={active.t} start={active.a} end={active.b} y={y} size={size} /> : null}
      {tag ? <Word key="tag" t={TAGLINE.t} start={TAGLINE.a} end={TAGLINE.b} y={y} size={size - 8} weight={600} /> : null}
    </>
  );
};
