import React from 'react';
import {Composition, staticFile} from 'remotion';
import {Main} from './Video';
import T from '../public/timeline.json';

export const RemotionRoot: React.FC = () => (
  <Composition
    id="main"
    component={Main}
    durationInFrames={Math.round(T.total * 30)}
    fps={30}
    width={1080}
    height={1920}
  />
);
