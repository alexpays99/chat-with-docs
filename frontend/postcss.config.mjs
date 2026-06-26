// Tailwind CSS v4 is wired through its PostCSS plugin; no tailwind.config needed for our
// usage — theme tokens are declared with @theme in src/app/globals.css.
const config = {
  plugins: ["@tailwindcss/postcss"],
};

export default config;
