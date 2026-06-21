/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      fontFamily: {
        poppins: ['Poppins', 'sans-serif'],
      },
      colors: {
        bg:      '#0a0f1e',
        surface: '#0f172a',
        surf2:   '#1e293b',
        surf3:   '#334155',
        border:  '#1e293b',
        ink:     '#f1f5f9',
        ink2:    '#cbd5e1',
        ink3:    '#64748b',
        accent:  '#3b82f6',
        'accent-light': 'rgba(59,130,246,0.12)',
        red:     '#ef4444',
        'red-light': 'rgba(239,68,68,0.12)',
        amber:   '#f59e0b',
        'amber-light': 'rgba(245,158,11,0.12)',
        green:   '#22c55e',
        'green-light': 'rgba(34,197,94,0.12)',
        orange:  '#f97316',
        'orange-light': 'rgba(249,115,22,0.12)',
        violet:  '#8b5cf6',
      },
    },
  },
  plugins: [],
}
