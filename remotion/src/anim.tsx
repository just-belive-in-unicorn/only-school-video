import React from 'react';
import { interpolate, Easing, spring } from 'remotion';

/** Бібліотека появ тексту ONLY SCHOOL.
 *
 *  Кожен пресет — функція від прогресу 0…1 і від індексу літери, яка
 *  повертає стиль. Назви відповідають тим, що є в CapCut, але це наші
 *  реалізації, не копії пресетів.
 *
 *  Обмеження з refs/scenes.md діють тут так само:
 *  переліт ≤ 3%, жодних масок, прозорість однією кривою з рухом.
 */

export type Unit = 'line' | 'letter' | 'word';

export type Preset = {
  name: string;
  label: string;
  unit: Unit;
  stagger: number;   // кадрів між одиницями
  dur: number;       // кадрів на одиницю
  style: (p: number, i: number, fps: number) => React.CSSProperties;
};

const easeOut = (p: number) => 1 - Math.pow(1 - p, 3);
const easeInOut = (p: number) => (p < 0.5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2);

export const PRESETS: Preset[] = [
  {
    name: 'slide-down', label: 'ЗʼЇЗД ЗГОРИ', unit: 'line', stagger: 3, dur: 11,
    style: (p) => ({ transform: `translateY(${(easeOut(p) - 1) * 70}px)`, opacity: Math.min(1, p * 2.2) }),
  },
  {
    name: 'float-up', label: 'СПЛИВАННЯ', unit: 'line', stagger: 4, dur: 16,
    style: (p) => ({
      transform: `translateY(${(1 - easeOut(p)) * 46}px)`,
      opacity: easeOut(p),
      filter: p < 0.98 ? `blur(${(1 - easeOut(p)) * 7}px)` : undefined,
    }),
  },
  {
    name: 'bounce-down', label: 'ВІДСКОК', unit: 'line', stagger: 3, dur: 14,
    style: (p, i, fps) => {
      const s = spring({ frame: Math.round(p * 14), fps, config: { damping: 9, mass: 0.5, stiffness: 200 } });
      return { transform: `translateY(${(1 - Math.min(s, 1.03)) * 64}px)`, opacity: Math.min(1, p * 2.4) };
    },
  },
  {
    name: 'blur-in', label: 'З РОЗМИТТЯ', unit: 'line', stagger: 3, dur: 13,
    style: (p) => ({
      opacity: easeOut(p),
      filter: p < 0.98 ? `blur(${(1 - easeOut(p)) * 16}px)` : undefined,
      transform: `scale(${interpolate(easeOut(p), [0, 1], [1.03, 1])})`,
    }),
  },
  {
    name: 'wipe-down', label: 'ШТОРКА', unit: 'line', stagger: 4, dur: 12,
    style: (p) => ({
      clipPath: `inset(0 0 ${(1 - easeInOut(p)) * 100}% 0)`,
      opacity: 1,
    }),
  },
  {
    name: 'typewriter', label: 'ДРУКАРКА', unit: 'letter', stagger: 1.6, dur: 3,
    style: (p) => ({ opacity: p > 0.5 ? 1 : 0 }),
  },
  {
    name: 'letters-up', label: 'ЛІТЕРИ ЗНИЗУ', unit: 'letter', stagger: 0.9, dur: 10,
    style: (p) => ({ transform: `translateY(${(1 - easeOut(p)) * 54}px)`, opacity: easeOut(p) }),
  },
  {
    name: 'zoom-out', label: 'З БІЛЬШОГО', unit: 'line', stagger: 3, dur: 12,
    style: (p) => ({
      transform: `scale(${interpolate(easeOut(p), [0, 1], [1.28, 1])})`,
      opacity: Math.min(1, p * 2.2),
    }),
  },
  {
    name: 'shining', label: 'БЛИСК', unit: 'line', stagger: 0, dur: 20,
    style: (p) => ({
      opacity: 1,
      backgroundImage: `linear-gradient(104deg, #fff 0%, #fff ${p * 140 - 22}%, rgba(255,255,255,.55) ${p * 140 - 8}%, #fff ${p * 140 + 6}%, #fff 100%)`,
      WebkitBackgroundClip: 'text',
      backgroundClip: 'text',
    }),
  },
  {
    name: 'glitch', label: 'ГЛІТЧ', unit: 'line', stagger: 2, dur: 12,
    style: (p, i) => {
      const j = p < 0.75 ? (Math.sin(p * 47 + i) * (1 - p) * 9) : 0;
      return {
        transform: `translate(${j}px, ${(1 - easeOut(p)) * 10}px)`,
        opacity: p < 0.2 ? p * 5 : 1,
        textShadow: p < 0.8
          ? `${j * 0.7}px 0 rgba(255,0,80,.55), ${-j * 0.7}px 0 rgba(0,210,255,.55), 0 4px 24px rgba(0,0,0,.45)`
          : '0 4px 24px rgba(0,0,0,.45)',
      };
    },
  },
  {
    name: 'drop-down', label: 'ПАДІННЯ', unit: 'line', stagger: 3, dur: 12,
    style: (p) => {
      const f = Math.min(p / 0.72, 1);
      const fall = (1 - f * f) * -150;                  // прискорення, ease-in
      const land = p > 0.72 ? Math.sin((p - 0.72) / 0.28 * Math.PI) * 0.05 : 0;
      return { transform: `translateY(${fall}px) scaleY(${1 - land}) scaleX(${1 + land * 0.6})`,
               opacity: Math.min(1, p * 4) };
    },
  },
  {
    name: 'spin-down', label: 'ОБЕРТ', unit: 'line', stagger: 3, dur: 14,
    style: (p) => ({
      transform: `translateY(${(1 - easeOut(p)) * -90}px) rotate(${(1 - easeOut(p)) * -16}deg)`,
      opacity: Math.min(1, p * 2.4),
    }),
  },
  {
    name: 'flip-down', label: 'ПЕРЕВОРОТ', unit: 'line', stagger: 4, dur: 13,
    style: (p) => ({
      transform: `perspective(900px) rotateX(${(1 - easeOut(p)) * 78}deg)`,
      transformOrigin: '50% 0%',
      opacity: Math.min(1, p * 2.6),
    }),
  },
  {
    name: 'plop-down', label: 'ПЛЮХ', unit: 'line', stagger: 3, dur: 13,
    style: (p) => {
      const f = easeOut(Math.min(p / 0.7, 1));
      const sq = p > 0.7 ? Math.sin((p - 0.7) / 0.3 * Math.PI) * 0.06 : 0;
      return { transform: `translateY(${(1 - f) * -70}px) scale(${1 + sq * 0.5}, ${1 - sq})`,
               transformOrigin: '50% 100%', opacity: Math.min(1, p * 3) };
    },
  },
  {
    name: 'swing-down', label: 'МАЯТНИК', unit: 'line', stagger: 3, dur: 16,
    style: (p) => ({
      transform: `rotate(${Math.cos(p * Math.PI * 2.4) * (1 - p) * 7}deg) translateY(${(1 - easeOut(p)) * -44}px)`,
      transformOrigin: '50% 0%',
      opacity: Math.min(1, p * 2.6),
    }),
  },
  {
    name: 'throw-in', label: 'КИДОК ЗБОКУ', unit: 'line', stagger: 3, dur: 12,
    style: (p, i) => ({
      transform: `translateX(${(1 - easeOut(p)) * (i % 2 ? 1 : -1) * 260}px)`,
      opacity: Math.min(1, p * 3),
    }),
  },
  {
    name: 'scroll-down', label: 'БАРАБАН', unit: 'letter', stagger: 1.1, dur: 9,
    style: (p) => ({
      transform: `perspective(600px) rotateX(${(1 - easeOut(p)) * -82}deg) translateY(${(1 - easeOut(p)) * -26}px)`,
      opacity: Math.min(1, p * 3),
    }),
  },
  {
    name: 'fierce-stop', label: 'РІЗКЕ ГАЛЬМО', unit: 'line', stagger: 2, dur: 10,
    style: (p) => ({
      transform: `translateY(${(1 - Math.pow(p, 0.35)) * -210}px)`,   // летить швидко, гальмує різко
      opacity: Math.min(1, p * 5),
      filter: p < 0.5 ? `blur(${(0.5 - p) * 14}px)` : undefined,
    }),
  },
  {
    name: 'gradual-words', label: 'ПО СЛОВАХ', unit: 'word', stagger: 5, dur: 11,
    style: (p) => ({ transform: `translateY(${(1 - easeOut(p)) * 34}px)`, opacity: easeOut(p) }),
  },
  {
    name: 'dim-in', label: 'ІЗ ЗАТЕМНЕННЯ', unit: 'line', stagger: 3, dur: 15,
    style: (p) => ({
      opacity: 1,
      color: `rgba(255,255,255,${0.06 + easeOut(p) * 0.94})`,
      filter: `brightness(${0.35 + easeOut(p) * 0.65})`,
    }),
  },
];

export const byName = (n: string) => PRESETS.find((p) => p.name === n) ?? PRESETS[0];
