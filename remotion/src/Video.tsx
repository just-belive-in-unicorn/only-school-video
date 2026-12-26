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
@font-face{font-family:'Gilroy';src:url('${staticFile('Gilroy.ttf')}') format('truetype');font-weight:500;font-display:block}
@font-face{font-family:'Gilroy';src:url('${staticFile('Gilroy-Bold.ttf')}') format('truetype');font-weight:700;font-display:block}`;
  document.head.appendChild(el);
  Promise.all([
    (document as any).fonts.load('112px Druk'),
    (document as any).fonts.load('38px Gilroy'),
    (document as any).fonts.load('700 38px Gilroy'),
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
const INK = '#000000';
const ON_ACCENT: string = (T as any).on_accent ?? '#412402';
/* Колір тексту поверх main — із токена предмета, а не «білий завжди».
   У історії main (#EBA914) світлий: білий на ньому не проходить контраст. */
const ON_MAIN: string = (T as any).on_main ?? '#FFFFFF';
const RADIUS_S = 9;
const SHADOW_CARD = '0 12px 40px rgba(0,0,0,0.12)';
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
          // Маску прибрано. Будь-яке обрізання краєм маски при субпіксельному
          // зсуві давало зникнення окремих літер і рядків. Тепер рух і
          // прозорість — без жодного overflow: hidden.
          const d = a + li * 3;
          const p = Math.min(Math.max((frame - d) / 12, 0), 1);
          const e = 1 - Math.pow(1 - p, 3);
          return (
            <div
              key={li}
              style={{
                height: 112, display: 'flex', justifyContent: 'center', alignItems: 'flex-end',
                transform: `translate3d(0, ${(1 - e) * 44}px, 0)`,
                opacity: e,
              }}
            >
              {line.split(' ').map((word, wi) => {
                const plain = word.replace(/\*/g, '');
                // *СЛОВО* — акцент на все слово; БАНАН*А* — на одну літеру.
                const whole = /^\*.*\*[?!,.]?$/.test(word);
                const accAt = !whole && /\*/.test(word)
                  ? plain.length - (plain.endsWith('?') ? 2 : 1) : -1;
                return (
                  <span key={wi} style={{ display: 'inline-block', marginRight: 24, whiteSpace: 'nowrap' }}>
                    {plain.split('').map((ch, ci) => (
                      <span
                        key={ci}
                        style={{
                          display: 'inline-block',
                          fontFamily: 'Druk', fontSize: 112, lineHeight: '101px',
                          letterSpacing: '-0.05em',
                          color: whole || ci === accAt ? ACCENT : '#fff',
                          textShadow: '0 4px 24px rgba(0,0,0,0.45)',
                        }}
                      >
                        {ch}
                      </span>
                    ))}
                  </span>
                );
              })}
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
            <path d={d} stroke="rgba(255,255,255,.5)" strokeWidth={2.5} fill="none" strokeLinecap="round"
                  strokeDasharray={len} strokeDashoffset={len * (1 - k)} />
            {k > 0.92 ? (
              <polygon points="0,-8 18,0 0,8" fill="rgba(255,255,255,.5)"
                       transform={`translate(${e.x1} ${e.y1 + 46}) rotate(${ang})`} />
            ) : null}
          </g>
        );
      })}
    </svg>
  );
};

/** Рубрика «ТИПОВА ПОМИЛКА», варіант «ярлик + картка» — за еталоном
 *  assets/Rubrics/rubric-typical-mistake.png:
 *  ярлик сидить на лівому верхньому куті й перекриває рамку, значок —
 *  жовтий трикутник у білому квадраті, формула — окремою смугою на всю
 *  ширину вмісту, текст правила над нею, вирівнювання вліво. */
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
  const shown = (card.pairs ?? []).filter((p: any) => frame >= Math.round(p.a * fps));

  return (
    <div
      style={{
        position: 'absolute', left: 180, width: 720,
        bottom: 1920 - (SUB_TOP - 36),
        display: 'flex', flexDirection: 'column', alignItems: 'stretch', gap: 12,
        opacity: k, transform: `translateY(${interpolate(k, [0, 1], [20, 0])}px)`,
      }}
    >
      <div style={{ paddingTop: 28 }}>
        {/* ярлик */}
        <div
          style={{
            position: 'relative', zIndex: 2, marginLeft: 0,
            display: 'inline-flex', alignItems: 'center', gap: 12, height: 56,
            background: ACCENT, borderRadius: RADIUS_S, padding: '0 20px 0 8px',
          }}
        >
          <span style={{ width: 40, height: 40, borderRadius: RADIUS_S, background: '#fff',
                         display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
            <svg width="26" height="26" viewBox="0 0 24 24">
              <path d="M12 3.2 22 20.4H2L12 3.2z" fill="#FFC400" />
              <path d="M12 9.2v5.1" stroke="#111" strokeWidth="2.1" strokeLinecap="round" />
              <circle cx="12" cy="17.3" r="1.25" fill="#111" />
            </svg>
          </span>
          <span style={{ fontFamily: 'Gilroy', fontWeight: 700, fontSize: 28, color: ON_ACCENT,
                         letterSpacing: '0.01em', paddingTop: '0.076em', whiteSpace: 'nowrap' }}>
            ТИПОВА ПОМИЛКА
          </span>
        </div>
        {/* картка: верхній лівий кут перекритий ярликом */}
        <div
          style={{
            marginTop: -12, background: '#fff', border: `3px solid ${ACCENT}`,
            borderRadius: RADIUS_S, borderTopLeftRadius: 0,
            padding: '26px 28px 24px', boxShadow: SHADOW_CARD, textAlign: 'left',
          }}
        >
          <div
            style={{
              fontFamily: 'Gilroy', fontWeight: 700, fontSize: 42, lineHeight: '50px',
              letterSpacing: '-0.01em', color: MAIN, textAlign: 'left',
            }}
          >
            {card.formula}
          </div>
        </div>
      </div>

      {/* приклади: правильна форма — кольором і підкресленням, як на еталоні */}
      {shown.map((p: any, i: number) => {
        const pk = Math.min(
          spring({ frame: frame - Math.round(p.a * fps), fps,
                   config: { damping: 15, mass: 0.55, stiffness: 175 } }),
          k,
        );
        return (
          <div
            key={i}
            style={{
              display: 'flex', alignItems: 'center', gap: 12, alignSelf: 'flex-start',
              background: '#fff', borderRadius: 999, height: 60, padding: '0.076em 24px 0',
              boxShadow: SHADOW_CARD,
              opacity: pk, transform: `translateX(${interpolate(pk, [0, 1], [-16, 0])}px)`,
              fontFamily: 'Gilroy', fontSize: 32, color: INK, whiteSpace: 'nowrap',
            }}
          >
            <span style={{ color: 'rgba(0,0,0,.40)', textDecoration: 'line-through' }}>{p.bad}</span>
            <span style={{ color: 'rgba(0,0,0,.40)' }}>→</span>
            <span>
              {p.good.slice(0, -1)}
              <span style={{ color: MAIN, fontWeight: 700, borderBottom: `3px solid ${MAIN}` }}>
                {p.good.slice(-1)}
              </span>
            </span>
          </div>
        );
      })}
    </div>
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
  const fg = hero === 1 ? ON_MAIN : ON_ACCENT;
  return (
    <div
      style={{
        position: 'absolute', left: 0, right: 0, top: small ? SUB_TOP - 4 : SUB_TOP,
        display: 'flex', justifyContent: 'center', opacity: k,
      }}
    >
      <span
        style={{
          fontFamily: 'Gilroy', fontSize: small ? 36 : 40, lineHeight: '1',
          letterSpacing: '-0.01em',
          height: small ? 60 : 72, display: 'inline-flex', alignItems: 'center',
          paddingTop: '0.076em',
          background: bg, color: fg, padding: small ? '0.076em 24px 0' : '0.076em 36px 0',
          borderRadius: 999,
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
                      <span style={{ color: ACCENT }}>{bare.slice(-1)}</span>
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
/** Стікер «Питання» (дизайн-система, §6): шапка кольору main з малим
 *  підписом, біле тіло, питання по центру. Ставимо, коли питання лунає
 *  в кадрі з іншого боку розмови. */
const QuestionSticker: React.FC<{ frame: number; fps: number }> = ({ frame, fps }) => {
  const q = (T as any).question;
  if (!q) return null;
  const a = Math.round(q.a * fps);
  const b = Math.round(q.b * fps);
  if (frame < a - 1 || frame > b) return null;
  const inS = spring({ frame: frame - a, fps, config: { damping: 15, mass: 0.6, stiffness: 170 } });
  const out = interpolate(frame, [b - 8, b], [1, 0], {
    extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.in(Easing.cubic),
  });
  const k = Math.min(inS, out);
  return (
    <div
      style={{
        position: 'absolute', left: 220, width: 640,
        bottom: 1920 - (SUB_TOP - 36),
        opacity: k,
        transform: `translateY(${interpolate(k, [0, 1], [24, 0])}px)`,
      }}
    >
      <div
        style={{
          background: MAIN, color: ON_MAIN, borderRadius: '40px 40px 0 0',
          padding: '18px 36px 14px', fontFamily: 'Gilroy', fontSize: 28,
          letterSpacing: '0.02em', textTransform: 'uppercase',
        }}
      >
        {q.label}
      </div>
      <div
        style={{
          background: '#fff', borderRadius: '0 0 40px 40px', padding: '36px 48px',
          fontFamily: 'Gilroy', fontSize: 42, lineHeight: 1.15, color: INK,
          textAlign: 'center', boxShadow: SHADOW_CARD,
        }}
      >
        {q.text}
      </div>
    </div>
  );
};

const CtaCard: React.FC<{ frame: number; fps: number }> = ({ frame, fps }) => {
  const c = (T as any).cta;
  if (!c) return null;
  const a = Math.round(c.a * fps);
  if (frame < a) return null;
  /* Варіант «кодове слово» (дизайн-система §1): фраза Body + саме слово на
     пілюлі accent текстом on-accent. Слово в кадрі рівно один раз, тому
     справжній скрін обрізаний так, щоб іншого кодового слова в ньому не було.
     Точний скрін тут дозволений саме як соціальний доказ. */
  if (c.code) {
    const k = spring({ frame: frame - a, fps, config: { damping: 16, mass: 0.6, stiffness: 160 } });
    const k2 = spring({ frame: frame - a - 9, fps, config: { damping: 15, mass: 0.55, stiffness: 170 } });
    return (
      <div
        style={{
          position: 'absolute', left: 120, width: 840, bottom: 1920 - (SUB_TOP - 36),
          opacity: k, transform: `translateY(${interpolate(k, [0, 1], [28, 0])}px)`,
        }}
      >
        <Img
          src={staticFile(c.image)}
          style={{ width: 840, display: 'block', borderRadius: 24, boxShadow: SHADOW_CARD }}
        />
        <div
          style={{
            marginTop: 28, opacity: k2,
            transform: `translateY(${interpolate(k2, [0, 1], [12, 0])}px)`,
            display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 18,
            fontFamily: 'Gilroy', fontSize: 40, color: '#fff',
            textShadow: '0 4px 24px rgba(0,0,0,0.45)',
          }}
        >
          <span>{c.lead}</span>
          <span
            style={{
              background: ACCENT, color: ON_ACCENT, borderRadius: 999,
              padding: '0.076em 36px 0', height: 72, display: 'flex', alignItems: 'center',
              fontSize: 44, fontWeight: 700, letterSpacing: '-0.01em',
            }}
          >
            {c.code}
          </span>
        </div>
      </div>
    );
  }
  const k = spring({ frame: frame - a, fps, config: { damping: 16, mass: 0.6, stiffness: 160 } });
  const k2 = spring({ frame: frame - a - 8, fps, config: { damping: 15, mass: 0.55, stiffness: 170 } });
  return (
    <div
      style={{
        position: 'absolute', left: 180, width: 720, bottom: 1920 - (SUB_TOP - 36),
        transform: `translateY(${interpolate(k, [0, 1], [26, 0])}px)`,
        opacity: k,
        background: '#fff', borderRadius: 24, padding: '24px 28px',
        boxShadow: SHADOW_CARD,
      }}
    >
      <div style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
        <div style={{ width: 56, height: 56, borderRadius: RADIUS_S, background: MAIN, flexShrink: 0,
                      display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
          <div style={{ width: 24, height: 30, borderRadius: 4, background: '#fff' }} />
        </div>
        <div>
          <div style={{ fontFamily: 'Gilroy', fontSize: 30, color: INK }}>{c.title}</div>
          <div style={{ fontFamily: 'Gilroy', fontSize: 24, color: '#8A8A94' }}>{c.channel}</div>
        </div>
      </div>
      <div
        style={{
          marginTop: 18, opacity: k2,
          transform: `translateY(${interpolate(k2, [0, 1], [10, 0])}px)`,
          background: MAIN, color: '#fff', borderRadius: 999, padding: '16px 0',
          textAlign: 'center', fontFamily: 'Gilroy', fontSize: 28,
        }}
      >
        {c.button}
      </div>
    </div>
  );
};

/** Перехід glare: діагональний світловий відблиск, що пробігає кадром.
 *  Ставимо на стик «заголовок → пояснення» і на кожну сильну зміну
 *  візуальних елементів. */
const Glare: React.FC<{ frame: number; fps: number }> = ({ frame, fps }) => {
  const list: number[] = (T as any).transitions ?? [];
  const dur = Math.round(((T as any).glare_dur ?? 0.30) * fps);
  const hit = list.map((t) => Math.round(t * fps)).find((f) => frame >= f - dur / 2 && frame <= f + dur / 2);
  if (hit === undefined) return null;
  const p = (frame - (hit - dur / 2)) / dur;              // 0…1
  const x = interpolate(p, [0, 1], [-70, 170]);            // пробіг смуги, %
  const soft = Math.sin(Math.PI * p);                      // пік посередині
  return (
    <AbsoluteFill style={{ pointerEvents: 'none' }}>
      <AbsoluteFill
        style={{
          background: `linear-gradient(104deg,
            rgba(255,255,255,0) ${x - 26}%,
            rgba(255,255,255,.26) ${x - 9}%,
            rgba(255,255,255,.80) ${x}%,
            rgba(255,255,255,.26) ${x + 9}%,
            rgba(255,255,255,0) ${x + 26}%)`,
          mixBlendMode: 'screen',
          opacity: soft,
        }}
      />
      <AbsoluteFill style={{ background: '#fff', opacity: soft * 0.07 }} />
    </AbsoluteFill>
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
      <QuestionSticker frame={frame} fps={fps} />
      <Glare frame={frame} fps={fps} />
      <CtaCard frame={frame} fps={fps} />
    </AbsoluteFill>
  );
};
