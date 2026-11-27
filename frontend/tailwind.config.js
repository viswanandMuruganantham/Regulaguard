/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      fontFamily: { sans: ['"IBM Plex Sans"', "system-ui", "-apple-system", "Segoe UI", "Roboto", "sans-serif"] },
      colors: {
        navy: { 950: "#0B1426", 900: "#0F1B33", 800: "#172648", 700: "#22345C", 600: "#33497A" },
        canvas: "#F4F6F9",
        brand: { 50: "#EEF3FF", 100: "#DCE6FE", 600: "#1D4ED8", 700: "#1A43B8" },
      },
      boxShadow: { card: "0 1px 2px rgba(15,27,51,.06), 0 1px 3px rgba(15,27,51,.05)" },
    },
  },
  plugins: [],
};
