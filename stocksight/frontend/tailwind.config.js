/** @type {import('tailwindcss').Config} */
const v = (name) => `rgb(var(${name}) / <alpha-value>)`;

export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  darkMode: 'class',
  theme: {
    extend: {
      fontFamily: {
        body: 'var(--font-body)',
        head: 'var(--font-head)',
        // kept for older class names
        bebas: ['"Bebas Neue"', 'sans-serif'],
        poppins: ['"Poppins"', 'sans-serif'],
      },
      colors: {
        canvas: v('--c-bg'),
        surface: v('--c-surface'),
        'surface-2': v('--c-surface-2'),
        fg: v('--c-fg'),
        muted: v('--c-muted'),
        line: v('--c-line'),
        accent: v('--c-accent'),
        'accent-fg': v('--c-accent-fg'),
        up: v('--c-up'),
        down: v('--c-down'),
      },
      borderRadius: {
        card: 'var(--radius-card)',
        btn: 'var(--radius-btn)',
      },
      spacing: {
        card: 'var(--pad)',
        gap: 'var(--gap)',
      },
      gap: {
        card: 'var(--gap)',
      },
    },
  },
  plugins: [],
};
