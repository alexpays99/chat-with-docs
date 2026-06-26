# Frontend image: multi-stage build producing Next.js standalone output. Build context is ./frontend.

# 1) Install dependencies (cached unless the manifests change).
FROM node:20-slim AS deps
WORKDIR /app
COPY package.json package-lock.json* ./
# `npm ci` for reproducible installs when a lockfile exists; fall back on first build.
RUN npm ci || npm install

# 2) Build. NEXT_PUBLIC_* must be present here because it is inlined into the client bundle.
FROM node:20-slim AS builder
WORKDIR /app
ARG NEXT_PUBLIC_API_URL
ENV NEXT_PUBLIC_API_URL=$NEXT_PUBLIC_API_URL \
    NEXT_TELEMETRY_DISABLED=1
COPY --from=deps /app/node_modules ./node_modules
COPY . .
RUN npm run build

# 3) Minimal runtime: copy only the standalone server, static assets, and public files.
FROM node:20-slim AS runner
WORKDIR /app
ENV NODE_ENV=production \
    NEXT_TELEMETRY_DISABLED=1 \
    PORT=3000 \
    HOSTNAME=0.0.0.0
RUN useradd --uid 10001 --create-home nextjs
COPY --from=builder /app/public ./public
COPY --from=builder /app/.next/standalone ./
COPY --from=builder /app/.next/static ./.next/static
USER nextjs
EXPOSE 3000
CMD ["node", "server.js"]
