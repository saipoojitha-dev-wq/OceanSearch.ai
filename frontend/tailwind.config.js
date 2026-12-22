/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        abyss: "#020B13",
        oceanNavy: "#061826",
        oceanBlue: "#0A3145",
        marineTeal: "#087E8B",
        biolumCyan: "#64D8E8",
        softWhite: "#EAF4F5",
        parchment: "#F3EBDD",
        parchmentDeep: "#E6DAC5",
        inkDark: "#1A252C",
        inkSepia: "#463B2F",
      },
      fontFamily: {
        serif: ['"Cormorant Garamond"', "Georgia", "Cambria", "serif"],
        sans: ['"Plus Jakarta Sans"', "Inter", "system-ui", "sans-serif"],
        mono: ['"JetBrains Mono"', "ui-monospace", "monospace"],
      },
      backgroundImage: {
        "abyss-gradient":
          "radial-gradient(ellipse at 50% 0%, rgba(10, 49, 69, 0.55) 0%, #061826 48%, #020B13 100%)",
      },
    },
  },
  plugins: [],
};
