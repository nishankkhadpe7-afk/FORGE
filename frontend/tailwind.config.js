const v = (name) => `rgb(var(--${name}) / <alpha-value>)`;
/** @type {import('tailwindcss').Config} */
export default {
  darkMode: ['selector', '[data-theme="dark"]'],
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        graphite: Object.fromEntries([950,900,850,800,750,700,600,500,400,300,200,100].map((k) => [k, v(`g-${k}`)])),
        ember: {
          DEFAULT: v('ember'),
          hover: v('ember-hover'),
          ink: v('ember-ink'),
          tint: v('ember-tint'),
          soft: 'rgba(255, 122, 26, 0.14)',
          border: 'rgba(255, 122, 26, 0.45)',
          edge: 'rgba(255, 122, 26, 0.28)',
        },
        steel: {
          surface: v('steel-surface'),
          elevated: v('steel-elevated'),
          text: v('steel-text'),
          pass: v('pass'),
          'pass-soft': 'rgba(34, 197, 94, 0.14)',
          'pass-border': 'rgba(34, 197, 94, 0.38)',
        },
        ash: {
          surface: v('ash-surface'),
          muted: v('ash-muted'),
          dim: v('ash-dim'),
          fail: v('fail'),
          'fail-soft': 'rgba(239, 68, 68, 0.12)',
          'fail-border': 'rgba(239, 68, 68, 0.38)',
        },
        quarantine: {
          DEFAULT: v('quar'),
          text: v('quar-text'),
          soft: 'rgba(245, 158, 11, 0.12)',
          border: 'rgba(245, 158, 11, 0.42)',
        },
        forge: {
          bg: v('bg'),
          surface: v('surface'),
          elevated: v('elevated'),
          border: v('border'),
          'border-strong': v('border-strong'),
          ember: v('ember'),
          'ember-hover': v('ember-hover'),
          text: v('text'),
          muted: v('muted'),
          dim: v('dim'),
          pass: v('pass'),
          fail: v('fail'),
          pending: v('pending'),
          skip: v('skip'),
        },
      },
      fontFamily: {
        serif: ['"Cormorant Garamond"', 'Georgia', 'serif'],
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'ui-monospace', 'SFMono-Regular', 'Menlo', 'monospace'],
      },
      borderRadius: {
        forge: '0.5rem',
        'forge-lg': '0.75rem',
      },
      boxShadow: {
        'ember-glow': '0 0 0 1px rgba(255, 122, 26, 0.45), 0 0 22px -4px rgba(255, 122, 26, 0.32)',
        'steel-forged': '0 0 0 1px rgba(255, 122, 26, 0.25), var(--shadow-card)',
        'forge-card': 'var(--shadow-card)',
      },
      transitionDuration: {
        forge: '220ms',
        station: '360ms',
      },
      keyframes: {
        'ember-pulse': {
          '0%, 100%': {
            boxShadow: '0 0 0 1px rgba(255, 122, 26, 0.42), 0 0 16px -4px rgba(255, 122, 26, 0.28)',
          },
          '50%': {
            boxShadow: '0 0 0 1px rgba(255, 122, 26, 0.72), 0 0 26px -2px rgba(255, 122, 26, 0.48)',
          },
        },
      },
      animation: {
        'ember-pulse': 'ember-pulse 2.2s ease-in-out infinite',
      },
    },
  },
  plugins: [],
};
