/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        void: "#000000",
        graphite: {
          DEFAULT: "#292d30",
          hairline: "#292d30",
          dark: "#16191b",
          light: "#3a3f43"
        },
        bone: "#f0f0f0",
        ash: "#a1a4a5",
        smoke: "#abafb4",
        iron: "#6e727a",
        charcoal: "#464a4d",
        iris: {
          DEFAULT: "#9281f7",
          glow: "#baa7ff",
          dark: "#6852d6"
        },
        signal: {
          blue: "#3b9eff",
          sky: "#70b8ff"
        },
        pulse: {
          green: "#3ad389"
        },
        alarm: {
          red: "#ff9592",
          crimson: "#ff6465"
        },
        amber: {
          DEFAULT: "#ffca16",
          glow: "#ffd60a"
        }
      },
      fontFamily: {
        serif: ['Newsreader', 'Playfair Display', 'Georgia', 'serif'],
        sans: ['Inter', '-apple-system', 'BlinkMacSystemFont', 'system-ui', 'sans-serif'],
        mono: ['JetBrains Mono', 'ui-monospace', 'monospace']
      },
      borderRadius: {
        '6': '6px',
        '16': '16px',
        '24': '24px',
        card: '16px',
        input: '6px',
        button: '6px',
        badge: '6px'
      },
      boxShadow: {
        subtle: 'rgba(176, 199, 217, 0.145) 0px 0px 0px 1px',
        subtle2: 'rgb(0, 0, 0) 0px 0px 0px 8px'
      }
    },
  },
  plugins: [],
}
