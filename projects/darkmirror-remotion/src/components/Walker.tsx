import React from 'react';
import {T} from '../theme';

type Props = {
  x: number;
  phase: number;
  scale?: number;
  standing?: boolean;
  facing?: 1 | -1;
};

const THIGH = 62, SHIN = 62, UARM = 46, FARM = 42;

const Limb: React.FC<{ang: number; len: number; w: number; color: string; knee?: number; klen?: number; foot?: boolean}> = ({ang, len, w, color, knee = 0, klen = 0, foot = false}) => (
  <div style={{position: 'absolute', left: -w / 2, top: 0, width: w, height: len, transform: `rotate(${ang}deg)`, transformOrigin: `${w / 2}px 0px`}}>
    <div style={{position: 'absolute', inset: 0, background: color, borderRadius: w / 2}} />
    {klen > 0 ? (
      <div style={{position: 'absolute', left: 0, top: len, width: w, height: klen, transform: `rotate(${knee}deg)`, transformOrigin: `${w / 2}px 0px`}}>
        <div style={{position: 'absolute', inset: 0, background: color, borderRadius: w / 2}} />
        {foot ? <div style={{position: 'absolute', left: -8, top: klen - 9, width: w + 22, height: 9, background: color, borderRadius: 4}} /> : null}
      </div>
    ) : null}
  </div>
);

export const Walker: React.FC<Props> = ({x, phase, scale = 1, standing = false, facing = 1}) => {
  const p = standing ? 0 : phase;
  const swing = 24;
  const thighR = standing ? 11 : swing * Math.sin(p);
  const thighL = standing ? -13 : swing * Math.sin(p + Math.PI);
  const kneeR = standing ? 4 : 40 * Math.max(0, Math.sin(p + 1.15));
  const kneeL = standing ? 10 : 40 * Math.max(0, Math.sin(p + 1.15 + Math.PI));
  const bob = standing ? 0 : 5 * Math.cos(2 * p);
  const armR = standing ? 8 : 8 - 16 * Math.sin(p);
  const armL = standing ? -8 : -8 + 16 * Math.sin(p);
  const bag = standing ? 0 : 8 * Math.sin(p - 0.55);
  const headTilt = standing ? 0 : 1.6 * Math.sin(p * 2);

  return (
    <div style={{position: 'absolute', left: x, top: 1560, width: 0, height: 0,
      transform: `scale(${scale * facing}, ${scale})`}}>
      <div style={{position: 'absolute', left: -64, top: -10, width: 128, height: 28, borderRadius: '50%',
        background: 'radial-gradient(ellipse, rgba(0,0,0,0.60) 0%, rgba(0,0,0,0) 72%)'}} />

      <div style={{position: 'absolute', left: 0, top: bob, width: 0, height: 0,
        filter: 'drop-shadow(-5px 0 9px rgba(0,0,0,0.5))'}}>

        {/* ---- back arm ---- */}
        <div style={{position: 'absolute', left: 22, top: -158, width: 0, height: 0}}>
          <Limb ang={armL} len={UARM} w={19} color="#4d5c3a" knee={16} klen={FARM} />
        </div>

        {/* ---- back leg ---- */}
        <div style={{position: 'absolute', left: 0, top: 0, width: 0, height: 0}}>
          <Limb ang={thighL} len={THIGH} w={25} color="#cbbda0" knee={kneeL} klen={SHIN} foot />
        </div>

        {/* ---- torso (tapered) ---- */}
        <div style={{position: 'absolute', left: -36, top: -172, width: 72, height: 176,
          background: T.col.cream,
          clipPath: 'polygon(4% 0%, 96% 0%, 100% 92%, 92% 100%, 8% 100%, 0% 92%)',
          borderRadius: '26px 26px 14px 14px'}} />
        {/* shoulder shading for depth */}
        <div style={{position: 'absolute', left: -36, top: -172, width: 20, height: 176,
          background: 'rgba(0,0,0,0.10)',
          clipPath: 'polygon(0% 0%, 100% 0%, 100% 100%, 0% 100%)',
          borderRadius: '26px 0 0 14px'}} />

        {/* ---- neck + head ---- */}
        <div style={{position: 'absolute', left: -11, top: -186, width: 22, height: 18, background: T.col.cream, borderRadius: 4}} />
        <div style={{position: 'absolute', left: -29, top: -244, width: 58, height: 58, borderRadius: '50%',
          background: T.col.cream, transform: `rotate(${headTilt}deg)`, transformOrigin: '50% 100%'}} />

        {/* ---- bag, hanging off the back shoulder ---- */}
        <div style={{position: 'absolute', left: -66, top: -122, width: 34, height: 76, background: T.col.bag,
          borderRadius: 7, transform: `rotate(${bag}deg)`, transformOrigin: '50% -28px',
          boxShadow: '0 6px 14px rgba(0,0,0,0.45)'}}>
          <div style={{position: 'absolute', left: 3, top: -12, width: 28, height: 14,
            border: `4px solid ${T.col.olive}`, borderBottom: 'none', borderRadius: '9px 9px 0 0'}} />
        </div>

        {/* ---- front leg ---- */}
        <div style={{position: 'absolute', left: 0, top: 0, width: 0, height: 0}}>
          <Limb ang={thighR} len={THIGH} w={27} color={T.col.cream} knee={kneeR} klen={SHIN} foot />
        </div>

        {/* ---- front arm ---- */}
        <div style={{position: 'absolute', left: -24, top: -156, width: 0, height: 0}}>
          <Limb ang={armR} len={UARM} w={21} color={T.col.olive} knee={18} klen={FARM} />
        </div>
      </div>
    </div>
  );
};
