/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    './templates/**/*.html',
    './core/**/*.html',
    './**/*.html',
  ],
  theme: {
    extend: {
      fontFamily: {
        'noto': ['Noto Sans', 'sans-serif'],
        'momo': ['Momo Trust Display', 'serif'],
      },
    },
  },
  plugins: [],
}

