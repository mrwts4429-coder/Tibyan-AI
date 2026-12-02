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
          dark: '#F3F0E7',
          navy: '#0F203A',
          navyCard: '#FFFFFF',
          navyBorder: '#E8E2D6',
          emerald: '#117A54',
          emeraldLight: '#38A47D',
          emeraldDark: '#0B6042',
          gold: '#D4AF63',
          goldLight: '#EAD9AA',
          goldDark: '#A68235',
          ruby: '#B54745',
          rubyDark: '#843432',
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
