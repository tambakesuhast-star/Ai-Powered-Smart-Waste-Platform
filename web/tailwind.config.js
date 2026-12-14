/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        forest: "#1B4332",
        emeraldBrand: "#2D6A4F",
        limeBrand: "#84CC16",
        softWhite: "#F9FBF9",
        mintBg: "#ECFDF5",
        charcoal: "#1F2937",
      },
      fontFamily: {
        sans: [
          "Inter",
          "Noto Sans Devanagari",
          "Noto Sans Kannada",
          "Noto Sans Tamil",
          "Noto Sans Telugu",
          "Noto Sans Malayalam",
          "Noto Sans Bengali",
          "Noto Sans Gujarati",
          "Noto Sans Gurmukhi",
          "system-ui",
          "sans-serif",
        ],
      },
    },
  },
  plugins: [],
};
