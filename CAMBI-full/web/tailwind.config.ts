import type { Config } from 'tailwindcss'

const config: Config = {
  content: ['./src/**/*.{js,ts,jsx,tsx,mdx}'],
  theme: {
    extend: {
      colors: {
        brand: {
          50: '#eef2ff',
          100: '#e0e7ff',
          200: '#c7d2fe',
          300: '#a5b4fc',
          400: '#818cf8',
          500: '#6366f1',
          600: '#4f46e5',
          700: '#4338ca',
          800: '#3730a3',
          900: '#312e81',
          950: '#1e1b4b',
        },
        sidebar: {
          bg: '#0f172a',
          fg: '#e2e8f0',
          muted: '#94a3b8',
          border: '#1e293b',
          hover: '#1e293b',
          active: '#334155',
        },
      },
      width: {
        sidebar: '260px',
        'sidebar-collapsed': '72px',
      },
    },
  },
  plugins: [],
}

export default config
