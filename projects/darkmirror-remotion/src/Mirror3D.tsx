import React, {useLayoutEffect, useMemo, useRef} from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig, staticFile, interpolate} from 'remotion';
import {ThreeCanvas} from '@remotion/three';
import {useLoader} from '@react-three/fiber';
import {GLTFLoader} from 'three/examples/jsm/loaders/GLTFLoader.js';
import * as THREE from 'three';
import {T} from './theme';
import {Captions} from './components/Caption';
import {Grain} from './components/Atmosphere';

const CREAM = new THREE.Color('#efe4c8');

const Walker3D: React.FC<{t: number}> = ({t}) => {
  const gltf: any = useLoader(GLTFLoader, staticFile('models/Soldier.glb'));
  const scene = useMemo(() => {
    const s = gltf.scene;
    s.traverse((o: any) => {
      if (o.isMesh) {
        o.material = new THREE.MeshStandardMaterial({color: CREAM, roughness: 0.82, metalness: 0.0});
        o.castShadow = true;
        o.frustumCulled = false;
      }
    });
    return s;
  }, [gltf]);

  const mixer = useMemo(() => {
    const m = new THREE.AnimationMixer(scene);
    const clip = gltf.animations.find((a: any) => /walk/i.test(a.name)) || gltf.animations[0];
    const act = m.clipAction(clip);
    act.play();
    return m;
  }, [scene, gltf]);

  useLayoutEffect(() => {
    mixer.setTime(t);
  }, [mixer, t]);

  // walk toward camera: z from -2 to +3.2 across the clip
  const z = interpolate(t, [0, 15], [-2.6, 1.15]);
  return (
    <group position={[0.35, 0, z]} rotation={[0, 0, 0]} scale={1.0}>
      <primitive object={scene} />
      <mesh position={[-0.46, 0.98, -0.08]} rotation={[0, 0, 0.05]}>
        <boxGeometry args={[0.15, 0.29, 0.10]} />
        <meshStandardMaterial color="#a8231f" roughness={0.65} />
      </mesh>
      <mesh position={[-0.46, 1.16, -0.08]}>
        <torusGeometry args={[0.09, 0.014, 8, 20, Math.PI]} />
        <meshStandardMaterial color="#5c6b3f" roughness={0.8} />
      </mesh>
    </group>
  );
};

const City: React.FC = () => {
  const blocks = useMemo(() => {
    const out: {p: [number, number, number]; s: [number, number, number]}[] = [];
    let seed = 7;
    const rnd = () => ((seed = (seed * 1103515245 + 12345) & 0x7fffffff) / 0x7fffffff);
    for (let side = -1; side <= 1; side += 2) {
      let z = 4;
      for (let i = 0; i < 14; i++) {
        const w = 2.2 + rnd() * 2.6;
        const h = 6 + rnd() * 16;
        const d = 3 + rnd() * 4;
        out.push({p: [side * (4.6 + rnd() * 3.4), h / 2, z - d / 2], s: [w, h, d]});
        z -= d + 0.5 + rnd() * 1.4;
      }
    }
    return out;
  }, []);

  const windows = useMemo(() => {
    const out: {p: [number, number, number]; s: [number, number]}[] = [];
    let seed = 31;
    const rnd = () => ((seed = (seed * 1103515245 + 12345) & 0x7fffffff) / 0x7fffffff);
    for (const b of blocks) {
      const [bx, by, bz] = b.p;
      const [bw, bh, bd] = b.s;
      const cols = Math.max(1, Math.floor(bw / 1.1));
      const rows = Math.max(1, Math.floor(bh / 1.6));
      for (let c = 0; c < cols; c++) {
        for (let r = 0; r < rows; r++) {
          if (rnd() > 0.42) continue;
          const x = bx - bw / 2 + (c + 0.5) * (bw / cols);
          const y = 1.2 + r * (bh / rows);
          const zf = bz + bd / 2 + 0.02;
          out.push({p: [x, y, zf], s: [0.34, 0.5]});
        }
      }
    }
    return out;
  }, [blocks]);

  return (
    <group>
      {blocks.map((b, i) => (
        <mesh key={i} position={b.p}>
          <boxGeometry args={b.s} />
          <meshStandardMaterial color="#1b2a44" roughness={0.9} metalness={0.05} />
        </mesh>
      ))}
      {windows.map((w, i) => (
        <mesh key={'w' + i} position={w.p}>
          <planeGeometry args={w.s} />
          <meshBasicMaterial color={i % 5 === 0 ? '#f5cf85' : '#31425c'} />
        </mesh>
      ))}
    </group>
  );
};

const Scene: React.FC<{t: number}> = ({t}) => {
  const camZ = interpolate(t, [0, 15], [6.2, 3.4]);
  return (
    <>
      <color attach="background" args={['#05070d']} />
      <fogExp2 attach="fog" args={['#05070d', 0.019]} />
      <perspectiveCamera makeDefault position={[0, 1.62, camZ]} rotation={[-0.045, 0, 0]} fov={40} />
      <ambientLight intensity={1.25} color="#a8bcd8" />
      <directionalLight position={[-3, 4, 9]} intensity={1.5} color="#ffe9c2" />
      <directionalLight position={[5, 12, -8]} intensity={2.1} color="#f6e9cc" />
      <pointLight position={[2.6, 2.4, -5]} intensity={26} distance={14} color="#ffb457" />
      <City />
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, -10]}>
        <planeGeometry args={[120, 120]} />
        <meshStandardMaterial color="#06090f" roughness={0.5} metalness={0.4} />
      </mesh>
      <Walker3D t={t} />
    </>
  );
};

export const Mirror3D: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const t = frame / fps;
  return (
    <AbsoluteFill style={{background: '#05070d'}}>
      <ThreeCanvas width={width} height={height} camera={{position: [0, 1.62, 6.2], fov: 40}} gl={{antialias: true}}>
        <Scene t={t} />
      </ThreeCanvas>
      <AbsoluteFill style={{pointerEvents: 'none'}}>
        <div style={{
          position: 'absolute', left: '31%', top: 70, width: 320, height: 320, marginLeft: -160,
          borderRadius: '50%',
          background: 'radial-gradient(circle at 50% 50%, rgba(253,246,224,0.95) 0%, rgba(253,246,224,0.92) 38%, rgba(253,246,224,0.10) 46%, rgba(253,246,224,0) 62%)',
          filter: 'blur(1px)',
        }} />
        <Captions y={1395} size={68} />
      </AbsoluteFill>
      <Grain />
    </AbsoluteFill>
  );
};
