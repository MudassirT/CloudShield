/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        navy: {
          950: '#040812',
          900: '#071022',
          850: '#0c1830',
          800: '#122240',
        },
      },
    },
  },
  plugins: [],
}
