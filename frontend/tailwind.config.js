/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        bg: '#F7F7F5',
        surface: '#FFFFFF',
        ink: '#1C1F26',
        inkmuted: '#5B616E',
        border: '#E4E4E7',
        primary: {
          DEFAULT: '#4F46E5',
          dark: '#4338CA',
          light: '#EEF2FF',
        },
        insert: { DEFAULT: '#16A34A', bg: '#F0FDF4' },
        delete: { DEFAULT: '#DC2626', bg: '#FEF2F2' },
        update: { DEFAULT: '#D97706', bg: '#FFFBEB' },
        match: { DEFAULT: '#64748B', bg: '#F1F5F9' },
      },
      fontFamily: {
        display: ['"IBM Plex Sans"', 'sans-serif'],
        body: ['Inter', 'sans-serif'],
        mono: ['"IBM Plex Mono"', 'monospace'],
      },
    },
  },
  plugins: [],
}
