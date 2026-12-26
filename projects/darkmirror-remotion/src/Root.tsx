import React from 'react';
import {Composition} from 'remotion';
import {Mirror} from './Mirror';
import {Mirror3D} from './Mirror3D';
import {T} from './theme';

export const RemotionRoot: React.FC = () => (
  <>
    <Composition id="Mirror" component={Mirror} durationInFrames={T.dur} fps={T.fps} width={T.w} height={T.h} />
    <Composition id="Mirror3D" component={Mirror3D} durationInFrames={T.dur} fps={T.fps} width={T.w} height={T.h} />
  </>
);
