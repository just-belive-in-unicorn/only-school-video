import React from 'react';
import {
  AbsoluteFill, Img, staticFile, useCurrentFrame, useVideoConfig, spring, interpolate, Easing,
  delayRender, continueRender,
} from 'remotion';
import T from '../public/timeline.json';

// шрифти мають бути готові до першого кадру
const fontHandle = delayRender('fonts');
if (typeof document !== 'undefined') {
  const el = document.createElement('style');
  el.textContent = `
@font-face{font-family:'Druk';src:url('${staticFile('Druk.ttf')}') format('truetype');font-display:block}
@font-face{font-family:'Gilroy';src:url('${staticFile('Gilroy.ttf')}') format('truetype');font-display:block}`;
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
const SUB_TOP: number = (T as any).subtitle_top ?? 1180;

/** back.out із перельотом 3% замість 17%: HyperFrames дає 1.7, але на
 *  кеглі 112 px це стрибок у 19 px, який читається як удар. */
const backOut = (t: number, s = 0.3) => {
  const u = t - 1;
  return 1 + (s + 1) * u * u * u + s * u * u;
};

const pad = (n: number) => String(n).padStart(4, '0');

/* ───────────────────────── заголовок ───────────────────────── */

const Title: React.FC<{ frame: number; fps: number }> = ({ frame, fps }) => {
  const a = Math.round(T.title.a * fps);
  const b = Math.round(T.title.b * fps);
  if (frame < a - 1 || frame > b) return null;

  const lines = T.title.text.split('<br>').map((l) => l.split(' '));
  const out = interpolate(frame, [b - 7, b], [1, 0], {
    extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.in(Easing.cubic),
  });
  const scrim = interpolate(frame, [a, a + 6, b - 6, b], [0, 1, 1, 0], {
    extrapolateLeft: 'clamp', extrapolateRight: 'clamp',
  });

  let idx = 0;
  return (
    <>
      <AbsoluteFill
        style={{
          background: 'linear-gradient(to top, rgba(0,0,0,.54) 0%, rgba(0,0,0,.42) 24%, rgba(0,0,0,0) 48%)',
          opacity: scrim,
        }}
      />
      <div
        style={{
          position: 'absolute', left: 0, right: 0, top: 1000,
          textAlign: 'center', opacity: out,
        }}
      >
        {lines.map((wordsOfLine, li) => (
          <div
            key={li}
            style={{
              height: 118, overflow: 'hidden', position: 'relative',
              display: 'flex', justifyContent: 'center', alignItems: 'flex-end',
            }}
          >
            {wordsOfLine.map((word, wi) => {
              // прозорість анімується на слово цілком: коли кожен гліф
              // проявляється окремо, рядок мерехтить
              const wordStart = a + idx * 0.75;
              const wordOpacity = Math.min(1, Math.max((frame - wordStart) / 5, 0));
              return (
              <span
                key={wi}
                style={{
                  display: 'inline-block', marginRight: 20, whiteSpace: 'nowrap',
                  opacity: wordOpacity,
                }}
              >
                {word.split('').map((ch, ci) => {
                  // bottom-up-letters: кожна літера піднімається з-під базової
                  // лінії на 0.85em, крок 0.025 с, крива back.out(1.7)
                  const d = a + idx++ * 0.75;
                  const p = Math.min(Math.max((frame - d) / 13, 0), 1);
                  const k = backOut(p);
                  return (
                    <span
                      key={ci}
                      style={{
                        display: 'inline-block',
                        fontFamily: 'Druk', fontSize: 112, lineHeight: '112px', color: '#fff',
                        textShadow: '0 4px 28px rgba(0,0,0,.45)',
                        transform: `translate3d(0, ${(1 - k) * 95}px, 0)`,
                      }}
                    >
                      {ch}
                    </span>
                  );
                })}
              </span>
              );
            })}
          </div>
        ))}
        {/* жовта лінія розкривається від центру під другим рядком */}
        <div style={{ display: 'flex', justifyContent: 'center', marginTop: 10 }}>
          <div
            style={{
              height: 10, borderRadius: 5, background: YELLOW,
              width: interpolate(
                spring({ frame: frame - (a + 8), fps, config: { damping: 16, mass: 0.6, stiffness: 150 } }),
                [0, 1], [0, 520],
              ),
            }}
          />
        </div>
      </div>
    </>
  );
};

/* ───────────────────────── плашки ───────────────────────── */

const Plate: React.FC<{
  text: string; hero: number; a: number; b: number; frame: number; fps: number; small?: boolean;
}> = ({ text, hero, a, b, frame, fps, small }) => {
  if (frame < a - 1 || frame > b) return null;
  const inS = spring({ frame: frame - a, fps, config: { damping: 14, mass: 0.55, stiffness: 190 } });
  const outK = interpolate(frame, [b - 6, b], [1, 0], {
    extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.in(Easing.cubic),
  });
  const k = Math.min(inS, outK);
  const bg = hero === 1 ? PURPLE : YELLOW;
  const fg = hero === 1 ? '#fff' : INK;
  return (
    <div
      style={{
        position: 'absolute', left: 0, right: 0, top: small ? SUB_TOP - 4 : SUB_TOP,
        display: 'flex', justifyContent: 'center', opacity: k,
      }}
    >
      <span
        style={{
          fontFamily: 'Gilroy', fontSize: small ? 32 : 38, lineHeight: small ? '56px' : '64px',
          background: bg, color: fg, padding: small ? '0 22px' : '0 28px', borderRadius: 24,
          transform: `scale(${interpolate(k, [0, 1], [0.94, 1])})`,
          whiteSpace: 'nowrap', boxShadow: '0 6px 26px rgba(0,0,0,.22)',
          maxWidth: 780, overflow: 'hidden',
        }}
      >
        {text}
      </span>
    </div>
  );
};

/* ───────────────────────── тестова картка ───────────────────────── */

const Card: React.FC<{ frame: number; fps: number }> = ({ frame, fps }) => {
  const [s0] = T.test.show[0];
  const a = Math.round(s0 * fps);
  if (frame < a - 1) return null;
  const k = spring({ frame: frame - a, fps, config: { damping: 15, mass: 0.6, stiffness: 160 } });
  const reveal = Math.round(T.test.reveal * fps);
  const t = frame / fps;
  const active = T.words.find((w) => t >= w.a && t < w.b);
  const done = frame >= reveal;
  return (
    <div
      style={{
        position: 'absolute', left: 180, width: 720, top: 1212,
        transform: `translateY(${interpolate(k, [0, 1], [38, 0])}px) scale(${interpolate(k, [0, 1], [0.95, 1])})`,
        opacity: k,
        background: '#fff', borderRadius: 28, padding: '22px 24px',
        boxShadow: '0 12px 40px rgba(0,0,0,.26)',
      }}
    >
      <div
        style={{ fontFamily: 'Gilroy', fontSize: 27, lineHeight: '36px', color: INK }}
        dangerouslySetInnerHTML={{
          __html: T.test.q.replace(/<b>/g, `<b style="background:${YELLOW};border-radius:6px;padding:1px 5px">`),
        }}
      />
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10, marginTop: 16 }}>
        {T.test.opts.map((o, i) => {
          const act = active && active.opt === i && !done;
          const right = i === T.test.correct;
          let bg = '#F2F2F4', fg = INK, op = 1;
          if (act) { bg = PURPLE; fg = '#fff'; }
          if (done) { if (right) { bg = GREEN; fg = '#fff'; } else { op = 0.38; } }
          const pop = done && right
            ? interpolate(spring({ frame: frame - reveal, fps, config: { damping: 9, mass: 0.5, stiffness: 210 } }), [0, 0.6, 1], [1, 1.03, 1])
            : act ? 1.03 : 1;
          return (
            <div
              key={i}
              style={{
                background: bg, color: fg, opacity: op, borderRadius: 14, padding: '10px 14px',
                fontFamily: 'Gilroy', fontSize: 22, display: 'flex', alignItems: 'center', gap: 8,
                transform: `scale(${pop})`,
              }}
            >
              <span
                style={{
                  width: 22, height: 22, borderRadius: 11, flexShrink: 0, fontSize: 14,
                  background: act || (done && right) ? 'rgba(255,255,255,.28)' : '#DCDCE2',
                  display: 'flex', alignItems: 'center', justifyContent: 'center',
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

/* ───────────────────────── композиція ───────────────────────── */

export const Main: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const t = frame / fps;
  const n = Math.min(frame + 1, durationInFrames);
  const reveal = Math.round(T.test.reveal * fps);
  const glow = frame >= reveal && frame < reveal + 23
    ? interpolate(frame, [reveal, reveal + 5, reveal + 23], [0, 1, 0], { extrapolateRight: 'clamp' })
    : 0;

  return (
    <AbsoluteFill style={{ background: '#000' }}>
      <Img src={staticFile(`f/${pad(n)}.jpg`)} style={{ width: 1080, height: 1920 }} />
      {glow > 0 ? (
        <AbsoluteFill style={{ boxShadow: `inset 0 0 120px 26px rgba(31,169,113,${glow * 0.55})` }} />
      ) : null}
      <Title frame={frame} fps={fps} />

      {/* кожна плашка монтується на власне вікно — елемент не може зникнути
          раптово, бо анімація виходу належить самій плашці */}
      {T.words.map((w, i) => (
        <Plate
          key={`c${i}`} text={w.chip} hero={2} small
          a={Math.round((w.a + 0.1) * fps)} b={Math.round(w.chip_b * fps)}
          frame={frame} fps={fps}
        />
      ))}
      {T.subs.map((s, i) => (
        <Plate
          key={`s${i}`} text={s.x} hero={s.h}
          a={Math.round(s.t * fps)} b={Math.round(s.e * fps)}
          frame={frame} fps={fps}
        />
      ))}

      <Card frame={frame} fps={fps} />
    </AbsoluteFill>
  );
};
