import {AbsoluteFill, useCurrentFrame, spring, useVideoConfig, interpolate} from 'remotion';
export const Smoke = () => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const s = spring({frame: f, fps, config: {damping: 14, stiffness: 120}});
  return (
    <AbsoluteFill style={{background: 'linear-gradient(#0a0d12,#1b2430)'}}>
      <AbsoluteFill style={{justifyContent: 'center', alignItems: 'center'}}>
        <div style={{width: 300 * s, height: 300 * s, borderRadius: '50%',
          background: 'radial-gradient(circle at 40% 35%, #f4ead2, #d9c9a3)',
          opacity: interpolate(f, [0, 12], [0, 1], {extrapolateRight: 'clamp'})}} />
        <div style={{color: '#fff', fontSize: 64, marginTop: 60, fontFamily: 'sans-serif'}}>ريموسن</div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
