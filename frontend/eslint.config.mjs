import { dirname } from "path";
import { fileURLToPath } from "url";
import { FlatCompat } from "@eslint/eslintrc";

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

// Bridge Next.js's shareable config into ESLint 9's flat-config format.
const compat = new FlatCompat({ baseDirectory: __dirname });

const eslintConfig = [
  ...compat.extends("next/core-web-vitals", "next/typescript"),
  {
    rules: {
      // No stray debug logging in shipped code; allow deliberate warnings/errors.
      "no-console": ["error", { allow: ["warn", "error"] }],
    },
  },
  { ignores: [".next/**", "node_modules/**"] },
];

export default eslintConfig;
