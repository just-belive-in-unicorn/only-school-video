import React from 'react';
import {Composition} from 'remotion';
import {Main} from './Video';
import {AnimDemo} from './AnimDemo';
import {PRESETS} from './anim';
import T from '../public/timeline.json';

export const RemotionRoot: React.FC = () => (
  <>
    <Composition
      id="main"
      component={Main}
      durationInFrames={Math.round(T.total * 30)}
      fps={30}
      width={1080}
      height={1920}
    />
    <Composition
      id="anims"
      component={AnimDemo}
      durationInFrames={PRESETS.length * 50}
      fps={30}
      width={1080}
      height={1920}
    />
  </>
);
