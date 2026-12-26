/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        brand: {
          navy: '#2563EB',
          dark: '#1E1B4B',
          orange: '#8B5CF6',
          amber: '#A78BFA',
          bg: '#090D18',
          text: '#F8FAFC',
          muted: '#94A3B8',
        },
      },
      fontFamily: {
        sans: ['"Plus Jakarta Sans"', '"Inter"', 'system-ui', 'sans-serif'],
      },
      boxShadow: {
        card: '0 2px 12px rgba(9, 45, 99, 0.06)',
        elevated: '0 10px 30px rgba(9, 45, 99, 0.12)',
      },
    },
  },
  plugins: [],
};
