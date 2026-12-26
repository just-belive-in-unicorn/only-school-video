import React from 'react';
import { AbsoluteFill, useCurrentFrame, useVideoConfig, staticFile, Img, interpolate } from 'remotion';
import { PRESETS } from './anim';

const TEXT = ['ДВА БАНАНА', 'ЧИ ДВА БАНАНИ?'];
const HOLD = 50; // кадрів на пресет

export const AnimDemo: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const idx = Math.min(Math.floor(frame / HOLD), PRESETS.length - 1);
  const local = frame - idx * HOLD;
  const P = PRESETS[idx];

  let n = 0;
  return (
    <AbsoluteFill style={{ background: '#000' }}>
      <Img src={staticFile('f/0300.jpg')} style={{ width: 1080, height: 1920, opacity: 0.88 }} />
      <AbsoluteFill style={{ background: 'linear-gradient(to top, rgba(0,0,0,.42) 0%, rgba(0,0,0,.30) 56%, rgba(0,0,0,0) 72%)' }} />
      <div style={{ position: 'absolute', left: 0, right: 0, top: 240, textAlign: 'center' }}>
        <span style={{ fontFamily: 'Gilroy', fontWeight: 700, fontSize: 44, color: '#97CBFB',
                       background: 'rgba(0,0,0,.55)', padding: '12px 28px', borderRadius: 999 }}>
          {idx + 1}. {P.label}
        </span>
        <div style={{ fontFamily: 'Gilroy', fontSize: 30, color: 'rgba(255,255,255,.75)', marginTop: 14 }}>
          {P.name} · {P.unit === 'line' ? 'рядок' : 'літера'}
        </div>
      </div>
      <div style={{ position: 'absolute', left: 0, right: 0, top: 900, textAlign: 'center' }}>
        {TEXT.map((line, li) => {
          if (P.unit === 'line') {
            const p = Math.min(Math.max((local - li * P.stagger) / P.dur, 0), 1);
            return (
              <div key={li} style={{ height: 112, display: 'flex', justifyContent: 'center', alignItems: 'flex-end' }}>
                <span style={{
                  fontFamily: 'Druk', fontSize: 112, lineHeight: '101px', letterSpacing: '-0.05em',
                  color: '#fff', textShadow: '0 4px 24px rgba(0,0,0,.45)', whiteSpace: 'nowrap',
                  ...P.style(p, li, fps),
                }}>{line}</span>
              </div>
            );
          }
          const units = P.unit === 'word' ? line.split(' ') : line.split('');
          return (
            <div key={li} style={{ height: 112, display: 'flex', justifyContent: 'center', alignItems: 'flex-end' }}>
              {units.map((ch, ci) => {
                const p = Math.min(Math.max((local - n++ * P.stagger) / P.dur, 0), 1);
                return (
                  <span key={ci} style={{
                    display: 'inline-block', fontFamily: 'Druk', fontSize: 112, lineHeight: '101px',
                    letterSpacing: '-0.05em', color: '#fff', textShadow: '0 4px 24px rgba(0,0,0,.45)',
                    whiteSpace: 'pre', marginRight: P.unit === 'word' ? 24 : 0,
                    ...P.style(p, ci, fps),
                  }}>{ch}</span>
                );
              })}
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};
