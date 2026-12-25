import {Composition} from 'remotion';
import {Mirror} from './Mirror';
import {T} from './theme';
export const RemotionRoot = () => (
  <Composition id="Mirror" component={Mirror} durationInFrames={T.dur} fps={T.fps} width={T.w} height={T.h} />
);
