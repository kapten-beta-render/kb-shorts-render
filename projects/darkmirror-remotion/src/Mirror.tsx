import React from 'react';
import {AbsoluteFill, Audio, staticFile, useCurrentFrame, useVideoConfig, interpolate, spring, Easing} from 'remotion';
import {T} from './theme';
import {Sky, Moon, Grain, Vignette, Grade} from './components/Atmosphere';
import {FarLayer, MidLayer, Awning, Lamp, Ground, NearLayer, StreetLamp, GROUND_Y} from './components/Street';
import {Walker} from './components/Walker';
import {Captions} from './components/Caption';

const CUTS = [0, 90, 180, 270, 360, 450];

type Cam = {z: number; camX: number; camY: number; figX: number; phase: number; standing: boolean; doorOpen: number};

const frameCam = (f: number, fps: number): Cam => {
  const shot = Math.min(4, Math.floor(f / 90));
  const l = f - shot * 90;
  const u = l / 90;
  let z = 1, camX = 470, figX = 700, standing = false, phase = 0, doorOpen = 0;
  const walk = (dist: number) => (dist / 62) * Math.PI; // 62 world px per step

  if (shot === 0) {
    z = interpolate(u, [0, 1], [1.02, 1.07], {easing: Easing.bezier(0.16, 1, 0.3, 1)});
    camX = interpolate(u, [0, 1], [380, 585], {easing: Easing.bezier(0.4, 0, 0.6, 1)});
    figX = interpolate(u, [0, 1], [610, 800]);
    phase = walk(figX - 610);
  } else if (shot === 1) {
    z = interpolate(u, [0, 1], [1.72, 1.80], {easing: Easing.bezier(0.16, 1, 0.3, 1)});
    figX = interpolate(u, [0, 1], [820, 985]);
    camX = figX - 105;
    phase = walk(figX - 820 + 190);
  } else if (shot === 2) {
    z = interpolate(u, [0, 1], [1.86, 1.94], {easing: Easing.bezier(0.16, 1, 0.3, 1)});
    figX = interpolate(u, [0, 1], [1010, 1152]);
    camX = interpolate(u, [0, 1], [1090, 1160], {easing: Easing.bezier(0.4, 0, 0.6, 1)});
    phase = walk(figX - 1010 + 165);
  } else if (shot === 3) {
    z = interpolate(u, [0, 1], [1.98, 2.06], {easing: Easing.bezier(0.16, 1, 0.3, 1)});
    camX = 1195;
    figX = 1152;
    standing = true;
    doorOpen = spring({frame: l - 18, fps, config: T.spring.soft, durationInFrames: 34});
  } else {
    z = interpolate(u, [0, 1], [2.06, 1.0], {easing: Easing.bezier(0.65, 0, 0.35, 1)});
    camX = interpolate(u, [0, 1], [1195, 700], {easing: Easing.bezier(0.65, 0, 0.35, 1)});
    figX = 1152;
    standing = true;
    doorOpen = 1;
  }
  const camY = GROUND_Y - 690 / z;
  return {z, camX, camY, figX, phase, standing, doorOpen};
};

const Layer: React.FC<{z: number; camX: number; camY: number; parallax: number; children: React.ReactNode}> = ({z, camX, camY, parallax, children}) => (
  <div style={{position: 'absolute', left: 0, top: 0, width: 0, height: 0,
    transform: `translate(${540 - camX * parallax * z}px, ${960 - camY * z}px) scale(${z})`,
    transformOrigin: '0 0'}}>
    {children}
  </div>
);

export const Mirror: React.FC = () => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const {z, camX, camY, figX, phase, standing, doorOpen} = frameCam(f, fps);
  const moonX = 760 - camX * 0.10 + 40;
  const moonY = 330 - (camY - 870) * 0.10;
  const moonR = 122;

  return (
    <AbsoluteFill style={{background: T.col.skyTop, overflow: 'hidden', filter: 'saturate(0.86) contrast(1.04)'}}>
      <Sky />
      <Moon x={moonX} y={moonY} r={moonR} opacity={0.95} />

      <Layer z={z} camX={camX} camY={camY} parallax={0.45}><FarLayer /></Layer>
      <Layer z={z} camX={camX} camY={camY} parallax={1}>
        <MidLayer doorOpen={doorOpen} />
        <Awning />
        <Lamp glow={1 + doorOpen * 0.8} />
        <Ground doorOpen={doorOpen} />
        <StreetLamp x={150} />
        <StreetLamp x={2640} />
        <Walker x={figX} phase={phase} scale={1} standing={standing} />
      </Layer>
      <Layer z={z} camX={camX} camY={camY} parallax={1.35}><NearLayer /></Layer>

      <Grade />
      <Grain opacity={0.15} />
      <Vignette />
      <Captions y={shotCaptionY(f)} size={74} />
      <Audio src={staticFile('narration.m4a')} />
    </AbsoluteFill>
  );
};

function shotCaptionY(f: number): number {
  const shot = Math.min(4, Math.floor(f / 90));
  if (shot === 0) return 880;
  if (shot === 4) return 470;
  return 560;
}
