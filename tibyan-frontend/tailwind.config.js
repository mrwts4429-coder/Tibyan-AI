/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        tibyan: {
          dark: '#070C18',
          navy: '#0B132B',
          navyCard: '#111E38',
          navyBorder: '#1E3156',
          emerald: '#10B981',
          emeraldLight: '#34D399',
          emeraldDark: '#047857',
          gold: '#D4AF37',
          goldLight: '#F3E5AB',
          goldDark: '#997D21',
          ruby: '#EF4444',
          rubyDark: '#991B1B',
        }
      },
      fontFamily: {
        cairo: ['Cairo', 'sans-serif'],
        amiri: ['Amiri', 'serif'],
      }
    },
  },
  plugins: [],
}
