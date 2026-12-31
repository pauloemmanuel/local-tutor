const SKILLS = ['listen', 'words', 'grammar', 'speak', 'talk'];
const TONED = [...SKILLS, 'good', 'warn', 'bad'];
const NAMES = [
  'page', 'panel', 'sunken', 'line', 'ink', 'soft', 'accent', 'onaccent', 'sign',
  ...TONED, ...TONED.map((name) => `${name}-soft`),
];

/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  // Skill classes are often built from data, as in `bg-${skill}`.
  safelist: [{ pattern: new RegExp(`^(bg|text|border)-(${SKILLS.join('|')})(-soft)?$`) }],
  theme: {
    extend: {
      // The values are in src/index.css. color-mix keeps opacity classes such as bg-ink/50 working.
      colors: Object.fromEntries(NAMES.map((name) => [
        name, `color-mix(in srgb, var(--c-${name}) calc(<alpha-value> * 100%), transparent)`,
      ])),
      fontFamily: {
        sans: ['"Overpass Variable"', 'Overpass', 'system-ui', 'sans-serif'],
      },
      keyframes: {
        pulseDot: {
          '0%, 100%': { opacity: '1' },
          '50%': { opacity: '0.45' },
        },
      },
      animation: {
        pulseDot: 'pulseDot 1.2s ease-in-out infinite',
      },
    },
  },
  plugins: [],
};
