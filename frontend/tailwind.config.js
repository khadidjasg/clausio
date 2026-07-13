/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        brand: {
          50: "#EEEDFE",
          500: "#7F77DD",
          700: "#534AB7",
          900: "#26215C",
        },
      },
    },
  },
  plugins: [],
};
