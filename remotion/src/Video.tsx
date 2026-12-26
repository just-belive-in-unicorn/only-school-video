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

const MAIN: string = (T as any).main ?? '#5F4A8B';
const ACCENT: string = (T as any).accent ?? '#FCD213';
const PURPLE = MAIN;
const YELLOW = ACCENT;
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
  if (frame < a || frame > b) return null;

  const lines = T.title.text.split('<br>');
  const inK = interpolate(frame, [a, a + 7], [0, 1], {
    extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.out(Easing.cubic),
  });
  const out = interpolate(frame, [b - 7, b], [1, 0], {
    extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.in(Easing.cubic),
  });
  const arrows = (T as any).arrows;
  const topY = (T as any).title.top ?? 900;

  return (
    <>
      <AbsoluteFill
        style={{
          background: 'linear-gradient(to top, rgba(0,0,0,.30) 0%, rgba(0,0,0,.26) 46%, rgba(0,0,0,.20) 58%, rgba(0,0,0,0) 72%)',
          opacity: Math.min(inK, out),
        }}
      />
      {arrows ? (
        <ArrowsToProps frame={frame} fps={fps} topY={topY} out={out} data={arrows} />
      ) : null}
      <div style={{ position: 'absolute', left: 0, right: 0, top: topY, textAlign: 'center', opacity: out }}>
        {lines.map((line, li) => {
          // Підйом БЕЗ перельоту: з back.out рядок на перельоті виїжджає
          // вище за маску і верх літер обрізається — саме це читалось як
          // «рядок то зникає, то з'являється».
          const d = a + li * 4;
          const p = Math.min(Math.max((frame - d) / 11, 0), 1);
          const e = 1 - Math.pow(1 - p, 3);
          const rise = (1 - e) * 108;
          return (
            <div key={li} style={{ height: 108, overflow: 'hidden', position: 'relative' }}>
              <div
                style={{
                  position: 'absolute', inset: 0, display: 'flex',
                  justifyContent: 'center', alignItems: 'flex-end',
                  transform: `translate3d(0, ${rise}px, 0)`,
                }}
              >
                {line.split(' ').map((word, wi) => {
                  const plain = word.replace(/\*/g, '');
                  const accAt = /\*/.test(word) ? plain.length - (plain.endsWith('?') ? 2 : 1) : -1;
                  return (
                    <span key={wi} style={{ display: 'inline-block', marginRight: 24, whiteSpace: 'nowrap' }}>
                      {plain.split('').map((ch, ci) => (
                        <span
                          key={ci}
                          style={{
                            display: 'inline-block',
                            fontFamily: 'Druk', fontSize: 112, lineHeight: '101px',
                            letterSpacing: '-0.05em',
                            color: ci === accAt ? ACCENT : '#fff',
                            textShadow: '0 2px 14px rgba(0,0,0,.42)',
                          }}
                        >
                          {ch}
                        </span>
                      ))}
                    </span>
                  );
                })}
              </div>
            </div>
          );
        })}
      </div>
    </>
  );
};

/** Дві тонкі стрілки від заголовка до бананів, про які говорить викладачка.
 *  Положення бананів заздалегідь протрековане покадрово. */
const ArrowsToProps: React.FC<{
  frame: number; fps: number; topY: number; out: number; data: any;
}> = ({ frame, fps, topY, out, data }) => {
  const start = Math.round(data.from * fps);
  if (frame < start) return null;
  const pt = data.track[Math.min(frame, data.track.length - 1)];
  if (!pt || !pt[0] || !pt[1]) return null;

  const ends = [
    { x0: 372, y0: topY + 10, x1: pt[0][0], y1: pt[0][1] },
    { x0: 708, y0: topY + 10, x1: pt[1][0], y1: pt[1][1] },
  ];
  return (
    <svg width={1080} height={1920} style={{ position: 'absolute', left: 0, top: 0 }}>
      <defs>
        <filter id="ash" x="-30%" y="-30%" width="160%" height="160%">
          <feDropShadow dx="0" dy="2" stdDeviation="5" floodColor="rgba(0,0,0,.45)" />
        </filter>
      </defs>
      {ends.map((e, i) => {
        const k = spring({ frame: frame - start - i * 4, fps, config: { damping: 18, mass: 0.6, stiffness: 150 } });
        const mx = (e.x0 + e.x1) / 2 + (i === 0 ? -70 : 70);
        const my = (e.y0 + e.y1) / 2;
        const d = `M ${e.x0} ${e.y0} Q ${mx} ${my} ${e.x1} ${e.y1 + 46}`;
        const len = Math.hypot(e.x1 - e.x0, e.y1 - e.y0) * 1.35;
        const ang = Math.atan2(e.y1 + 46 - my, e.x1 - mx) * 180 / Math.PI;
        return (
          <g key={i} opacity={out * Math.min(1, k * 1.5)} filter="url(#ash)">
            <path d={d} stroke="#fff" strokeWidth={4} fill="none" strokeLinecap="round"
                  strokeDasharray={len} strokeDashoffset={len * (1 - k)} />
            {k > 0.92 ? (
              <polygon points="0,-9 20,0 0,9" fill="#fff"
                       transform={`translate(${e.x1} ${e.y1 + 46}) rotate(${ang})`} />
            ) : null}
          </g>
        );
      })}
    </svg>
  );
};

/** Правило — InfoCard за §3 дизайн-системи; приклади — чипи за §2:
 *  контурний чип із хрестиком (неправильно) і білий із бейджем-галочкою. */
const RuleCard: React.FC<{ frame: number; fps: number }> = ({ frame, fps }) => {
  const card = (T as any).card;
  if (!card) return null;
  const a = Math.round(card.a * fps);
  const end = card.b ? Math.round(card.b * fps) : 1e9;
  if (frame < a || frame > end) return null;
  const k = Math.min(
    spring({ frame: frame - a, fps, config: { damping: 16, mass: 0.6, stiffness: 150 } }),
    interpolate(frame, [end - 7, end], [1, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }),
  );
  return (
    <>
      {/* InfoCard: бейдж-іконка + назва secondary + зміст */}
      <div
        style={{
          position: 'absolute', left: 180, width: 720, top: card.top ?? 812,
          transform: `translateY(${interpolate(k, [0, 1], [24, 0])}px)`, opacity: k,
          background: '#fff', borderRadius: 40, padding: 48,
          boxShadow: '0 14px 44px rgba(0,0,0,.18)',
          display: 'flex', gap: 24, alignItems: 'flex-start',
        }}
      >
        <div style={{ width: 60, height: 60, borderRadius: 30, background: ACCENT, flexShrink: 0,
                      display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
          <svg width="28" height="28" viewBox="0 0 24 24" fill="none">
            <path d="M12 3v18M3 12h18" stroke={MAIN} strokeWidth="2.5" strokeLinecap="round" />
          </svg>
        </div>
        <div>
          <div style={{ fontFamily: 'Gilroy', fontSize: 28, lineHeight: '34px', color: '#8A8A94' }}>
            {card.label}
          </div>
          <div style={{ fontFamily: 'Gilroy', fontSize: 40, lineHeight: '50px', color: INK, marginTop: 6 }}>
            <span style={{ fontFamily: 'Druk', color: MAIN, letterSpacing: '-0.03em' }}>{card.head}</span>
            {' '}<span dangerouslySetInnerHTML={{ __html: card.rule }} />
          </div>
        </div>
      </div>

      {/* Чипи-приклади: кожна пара — окрема плашка */}
      <div style={{ position: 'absolute', left: 180, width: 720, top: (card.chipsTop ?? 1046) }}>
        {(card.pairs ?? []).map((p: any, i: number) => {
          const pa = Math.round(p.a * fps);
          if (frame < pa) return null;
          const pk = Math.min(
            spring({ frame: frame - pa, fps, config: { damping: 15, mass: 0.55, stiffness: 175 } }),
            k,
          );
          return (
            <div key={i} style={{ display: 'flex', gap: 12, marginBottom: 12, opacity: pk,
                                  transform: `translateX(${interpolate(pk, [0, 1], [-16, 0])}px)` }}>
              <span style={{ display: 'flex', alignItems: 'center', gap: 10, height: 60,
                             padding: '0 24px', borderRadius: 30,
                             background: 'rgba(255,255,255,.62)',
                             border: '2px solid rgba(26,26,28,.30)',
                             fontFamily: 'Gilroy', fontSize: 30, color: 'rgba(26,26,28,.62)' }}>
                <svg width="22" height="22" viewBox="0 0 24 24" fill="none">
                  <path d="M6 6l12 12M18 6L6 18" stroke="rgba(26,26,28,.62)" strokeWidth="2.5" strokeLinecap="round" />
                </svg>
                {p.bad}
              </span>
              <span style={{ display: 'flex', alignItems: 'center', gap: 10, height: 60,
                             padding: '0 24px 0 12px', borderRadius: 30, background: '#fff',
                             fontFamily: 'Gilroy', fontSize: 30, color: INK,
                             boxShadow: '0 8px 24px rgba(0,0,0,.18)' }}>
                <span style={{ width: 44, height: 44, borderRadius: 22, background: ACCENT,
                               display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                  <svg width="22" height="22" viewBox="0 0 24 24" fill="none">
                    <path d="M5 13l4 4 10-10" stroke={MAIN} strokeWidth="2.5"
                          strokeLinecap="round" strokeLinejoin="round" />
                  </svg>
                </span>
                {p.good}
              </span>
            </div>
          );
        })}
      </div>
    </>
  );
};

/* ───────────────────────── плашки субтитрів ───────────────────────── */

const Plate: React.FC<{
  text: string; hero: number; a: number; b: number; frame: number; fps: number;
  small?: boolean; hl?: string | null;
}> = ({ text, hero, a, b, frame, fps, small, hl }) => {
  if (frame < a - 1 || frame > b) return null;
  const inS = spring({ frame: frame - a, fps, config: { damping: 14, mass: 0.55, stiffness: 190 } });
  const outK = interpolate(frame, [b - 6, b], [1, 0], {
    extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.in(Easing.cubic),
  });
  const k = Math.min(inS, outK);
  const bg = hero === 1 ? MAIN : ACCENT;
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
          whiteSpace: 'nowrap', boxShadow: '0 6px 26px rgba(0,0,0,.22)', maxWidth: 780,
        }}
      >
        {hl
          ? text.split(' ').map((w, i, arr) => {
              const bare = w.replace(/,$/, '');
              return (
                <React.Fragment key={i}>
                  {bare === hl ? (
                    <>
                      {bare.slice(0, -1)}
                      <span style={{ color: ACCENT, fontWeight: 600 }}>{bare.slice(-1)}</span>
                      {w.endsWith(',') ? ',' : ''}
                    </>
                  ) : w}
                  {i < arr.length - 1 ? ' ' : ''}
                </React.Fragment>
              );
            })
          : text}
      </span>
    </div>
  );
};

/** Заключна картка: конспект у каналі викладачки. Оформлення наше —
 *  чужі логотипи й фірмовий стиль месенджера не відтворюємо. */
const CtaCard: React.FC<{ frame: number; fps: number }> = ({ frame, fps }) => {
  const c = (T as any).cta;
  if (!c) return null;
  const a = Math.round(c.a * fps);
  if (frame < a) return null;
  const k = spring({ frame: frame - a, fps, config: { damping: 16, mass: 0.6, stiffness: 160 } });
  const k2 = spring({ frame: frame - a - 8, fps, config: { damping: 15, mass: 0.55, stiffness: 170 } });
  return (
    <div
      style={{
        position: 'absolute', left: 180, width: 720, top: c.top ?? 880,
        transform: `translateY(${interpolate(k, [0, 1], [26, 0])}px)`,
        opacity: k,
        background: '#fff', borderRadius: 28, padding: '22px 24px',
        boxShadow: '0 14px 44px rgba(0,0,0,.28)',
      }}
    >
      <div style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
        <div style={{ width: 56, height: 56, borderRadius: 18, background: MAIN, flexShrink: 0,
                      display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
          <div style={{ width: 24, height: 30, borderRadius: 4, background: '#fff' }} />
        </div>
        <div>
          <div style={{ fontFamily: 'Gilroy', fontSize: 30, color: INK, fontWeight: 600 }}>{c.title}</div>
          <div style={{ fontFamily: 'Gilroy', fontSize: 24, color: '#8A8A94' }}>{c.channel}</div>
        </div>
      </div>
      <div
        style={{
          marginTop: 18, opacity: k2,
          transform: `translateY(${interpolate(k2, [0, 1], [10, 0])}px)`,
          background: MAIN, color: '#fff', borderRadius: 16, padding: '14px 0',
          textAlign: 'center', fontFamily: 'Gilroy', fontSize: 28,
        }}
      >
        {c.button}
      </div>
    </div>
  );
};

export const Main: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const t = frame / fps;
  const n = Math.min(frame + 1, durationInFrames);
  const reveal = (T as any).test ? Math.round((T as any).test.reveal * fps) : -999;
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
          frame={frame} fps={fps} hl={(s as any).hl}
        />
      ))}

      <RuleCard frame={frame} fps={fps} />
      <CtaCard frame={frame} fps={fps} />
    </AbsoluteFill>
  );
};
