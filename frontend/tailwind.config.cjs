/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./index.html", "./src/**/*.{js,jsx,ts,tsx,html}"],
  theme: {
    extend: {
      colors: {
        // brand using CSS var (works with modern tailwind setups)
        brand: {
          DEFAULT: 'rgb(var(--brand) / 1)',
        },
      },
      maxHeight: {
        'screen-70': '70vh'
      }
    },
  },
  plugins: [],
  safelist: [
    // si tu génères certaines classes dynamiquement en JS
    'bg-red-50', 'bg-green-50', 'text-indigo-600', 'text-red-600'
  ],
}
