import React from 'react';
import {
  AbsoluteFill, Img, staticFile, useCurrentFrame, useVideoConfig, spring, interpolate, Easing,
  delayRender, continueRender,
} from 'remotion';
import T from '../public/timeline.json';

// шрифти мають бути готові до першого кадру
const fontHandle = delayRender('fonts');
if (typeof document !== 'undefined') {
  const css = `
@font-face{font-family:'Druk';src:url('${staticFile('Druk.ttf')}') format('truetype');font-display:block}
@font-face{font-family:'Gilroy';src:url('${staticFile('Gilroy.ttf')}') format('truetype');font-display:block}`;
  const el = document.createElement('style');
  el.textContent = css;
  document.head.appendChild(el);
  Promise.all([
    (document as any).fonts.load('112px Druk'),
    (document as any).fonts.load('38px Gilroy'),
  ])
    .then(() => (document as any).fonts.ready)
    .then(() => continueRender(fontHandle))
    .catch(() => continueRender(fontHandle));
} else {
  continueRender(fontHandle);
}

const PURPLE = '#5F4A8B';
const YELLOW = '#FCD213';
const INK = '#1A1A1A';
const GREEN = '#1FA971';

const pad = (n: number) => String(n).padStart(4, '0');

/** Spring that both enters and leaves: 0 → 1 → 0 */
const inOut = (frame: number, a: number, b: number, fps: number, outDur = 7) => {
  const i = spring({ frame: frame - a, fps, config: { damping: 14, mass: 0.55, stiffness: 190 } });
  const o = interpolate(frame, [b - outDur, b], [1, 0], {
    extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.in(Easing.cubic),
  });
  return Math.min(i, o);
};

const Title: React.FC<{ frame: number; fps: number }> = ({ frame, fps }) => {
  const a = Math.round(T.title.a * fps);
  const b = Math.round(T.title.b * fps);
  if (frame < a - 1 || frame > b) return null;
  const lines = T.title.text.split('<br>');
  const scrim = interpolate(frame, [a, a + 6, b - 5, b], [0, 1, 1, 0], {
    extrapolateLeft: 'clamp', extrapolateRight: 'clamp',
  });
  return (
    <>
      <AbsoluteFill
        style={{
          background: `linear-gradient(to top, rgba(0,0,0,.52) 0%, rgba(0,0,0,.40) 22%, rgba(0,0,0,0) 46%)`,
          opacity: scrim,
        }}
      />
      <div style={{ position: 'absolute', left: 100, width: 880, top: 1020 }}>
        {lines.map((ln, i) => {
          const d = a + i * 5;
          const s = spring({ frame: frame - d, fps, config: { damping: 11, mass: 0.6, stiffness: 170 } });
          const out = interpolate(frame, [b - 6, b], [1, 0], {
            extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.in(Easing.cubic),
          });
          // шторка знизу вгору + пружинний наїзд + мікроповорот
          const reveal = interpolate(s, [0, 1], [100, 0]);
          const y = interpolate(s, [0, 1], [46, 0]);
          const sc = interpolate(s, [0, 0.62, 1], [0.9, 1.045, 1]);
          const blur = interpolate(s, [0, 0.55, 1], [11, 1.5, 0]);
          const rot = interpolate(s, [0, 1], [-3.2, 0]);
          // жовта смуга, що пробігає рядком
          const sweep = interpolate(frame, [d + 1, d + 11], [0, 1], {
            extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.out(Easing.cubic),
          });
          return (
            <div key={i} style={{ position: 'relative', height: 118, overflow: 'visible' }}>
              <div
                style={{
                  position: 'absolute', inset: 0,
                  clipPath: `inset(${reveal}% 0 0 0)`,
                  transform: `translateY(${y}px) scale(${sc}) rotate(${rot}deg)`,
                  transformOrigin: '0% 100%',
                  filter: `blur(${blur}px)`,
                  opacity: out * Math.min(1, s * 2.2),
                }}
              >
                <span
                  style={{
                    fontFamily: 'Druk', fontSize: 112, lineHeight: '112px', color: '#fff',
                    letterSpacing: '-0.01em', textShadow: '0 4px 26px rgba(0,0,0,.42)',
                    whiteSpace: 'nowrap', display: 'inline-block',
                  }}
                >
                  {ln}
                </span>
              </div>
              {sweep > 0 && sweep < 1 ? (
                <div
                  style={{
                    position: 'absolute', left: -10, top: 10, bottom: 10, width: 16,
                    background: YELLOW, borderRadius: 8, opacity: out * (1 - sweep) * 0.95,
                    transform: `translateX(${sweep * 880}px) scaleY(${1 - sweep * 0.3})`,
                    filter: 'blur(1px)',
                  }}
                />
              ) : null}
            </div>
          );
        })}
      </div>
    </>
  );
};

const Plate: React.FC<{
  text: string; hero: number; a: number; b: number; frame: number; fps: number; top: number; small?: boolean;
}> = ({ text, hero, a, b, frame, fps, top, small }) => {
  if (frame < a - 1 || frame > b) return null;
  const k = inOut(frame, a, b, fps);
  const bg = hero === 1 ? PURPLE : YELLOW;
  const fg = hero === 1 ? '#fff' : INK;
  const sc = interpolate(k, [0, 0.6, 1], [0.72, 1.05, 1]);
  return (
    <div
      style={{
        position: 'absolute', left: 0, right: 0, top, display: 'flex', justifyContent: 'center',
        opacity: Math.min(1, k * 1.6),
      }}
    >
      <span
        style={{
          fontFamily: 'Gilroy', fontSize: small ? 32 : 38, lineHeight: small ? '56px' : '64px',
          background: bg, color: fg, padding: small ? '0 22px' : '0 28px', borderRadius: 24,
          transform: `scale(${sc})`, whiteSpace: 'nowrap',
          boxShadow: '0 6px 26px rgba(0,0,0,.22)',
        }}
      >
        {text}
      </span>
    </div>
  );
};

const Card: React.FC<{ frame: number; fps: number }> = ({ frame, fps }) => {
  const [s0, s1] = T.test.show[0];
  const a = Math.round(s0 * fps);
  const b = Math.round(s1 * fps);
  if (frame < a - 1) return null;
  const k = spring({ frame: frame - a, fps, config: { damping: 15, mass: 0.6, stiffness: 160 } });
  const reveal = Math.round(T.test.reveal * fps);
  const t = frame / fps;
  const active = T.words.find((w) => t >= w.a && t < w.b);
  const isRevealed = frame >= reveal;
  return (
    <div
      style={{
        position: 'absolute', left: 180, width: 720, top: 1212,
        transform: `translateY(${interpolate(k, [0, 1], [38, 0])}px) scale(${interpolate(k, [0, 0.65, 1], [0.86, 1.03, 1])})`,
        opacity: Math.min(1, k * 1.8),
        background: '#fff', borderRadius: 28, padding: '22px 24px',
        boxShadow: '0 12px 40px rgba(0,0,0,.26)',
      }}
    >
      <div
        style={{ fontFamily: 'Gilroy', fontSize: 27, lineHeight: '36px', color: INK }}
        dangerouslySetInnerHTML={{ __html: T.test.q.replace(/<b>/g, `<b style="background:${YELLOW};border-radius:6px;padding:1px 5px">`) }}
      />
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10, marginTop: 16 }}>
        {T.test.opts.map((o, i) => {
          const isAct = active && active.opt === i && !isRevealed;
          const isRight = i === T.test.correct;
          let bg = '#F2F2F4', fg2 = INK, op = 1;
          if (isAct) { bg = PURPLE; fg2 = '#fff'; }
          if (isRevealed) {
            if (isRight) { bg = GREEN; fg2 = '#fff'; } else { op = 0.38; }
          }
          const pop = isRevealed && isRight
            ? interpolate(spring({ frame: frame - reveal, fps, config: { damping: 9, mass: 0.5, stiffness: 210 } }), [0, 0.6, 1], [1, 1.09, 1])
            : isAct ? 1.03 : 1;
          return (
            <div
              key={i}
              style={{
                background: bg, color: fg2, opacity: op, borderRadius: 14,
                padding: '10px 14px', fontFamily: 'Gilroy', fontSize: 22,
                display: 'flex', alignItems: 'center', gap: 8, transform: `scale(${pop})`,
              }}
            >
              <span
                style={{
                  width: 22, height: 22, borderRadius: 11, flexShrink: 0,
                  background: isAct || (isRevealed && isRight) ? 'rgba(255,255,255,.28)' : '#DCDCE2',
                  display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 14,
                }}
              >
                {'АБВГ'[i]}
              </span>
              {o}
            </div>
          );
        })}
      </div>
    </div>
  );
};

export const Main: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const t = frame / fps;
  const n = Math.min(frame + 1, durationInFrames);
  const reveal = Math.round(T.test.reveal * fps);
  const glow = frame >= reveal && frame < reveal + 23
    ? interpolate(frame, [reveal, reveal + 5, reveal + 23], [0, 1, 0], { extrapolateRight: 'clamp' })
    : 0;
  const chip = T.words.find((w) => t >= w.a + 0.1 && t < w.chip_b);
  const sub = T.subs.find((s) => t >= s.t && t < s.e);
  return (
    <AbsoluteFill style={{ background: '#000' }}>
      <Img src={staticFile(`f/${pad(n)}.jpg`)} style={{ width: 1080, height: 1920 }} />
      {glow > 0 ? (
        <AbsoluteFill style={{ boxShadow: `inset 0 0 120px 26px rgba(31,169,113,${glow * 0.55})` }} />
      ) : null}
      <Title frame={frame} fps={fps} />
      {chip ? (
        <Plate
          text={chip.chip} hero={2} top={1142}
          a={Math.round((chip.a + 0.1) * fps)} b={Math.round(chip.chip_b * fps)}
          frame={frame} fps={fps} small
        />
      ) : null}
      {sub ? (
        <Plate
          text={sub.x} hero={sub.h} top={1142}
          a={Math.round(sub.t * fps)} b={Math.round(sub.e * fps)}
          frame={frame} fps={fps}
        />
      ) : null}
      <Card frame={frame} fps={fps} />
    </AbsoluteFill>
  );
};
