/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        brand: {
          primary: "#427CA2",
          accent: "#FD9089",
          secondary: "#E5B699",
          sand: "#E9D1A9",
          muted: "#9AACB5",
        },
      },
    },
  },
  plugins: [],
};
