import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Emit a self-contained server bundle so the runtime Docker image stays small
  // (copies .next/standalone instead of the full node_modules tree).
  output: "standalone",
  reactStrictMode: true,
};

export default nextConfig;
