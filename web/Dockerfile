# Web image: Next.js 15 standalone server (same layout as the ParsPardaz frontends).
FROM node:20-alpine AS builder
WORKDIR /app

COPY package.json package-lock.json* ./
# Try each registry in turn so the build does not depend on one; override with NPM_REGISTRIES.
ARG NPM_REGISTRIES="https://registry.npmjs.org/ https://registry.npmmirror.com/"
RUN set -eu; \
    installed=0; \
    for registry in $NPM_REGISTRIES; do \
      echo "==> npm ci via $registry"; \
      if npm ci --no-audit --no-fund --registry "$registry"; then installed=1; break; fi; \
      echo "==> $registry failed, trying the next registry"; \
    done; \
    [ "$installed" = 1 ]

COPY . .
ENV NEXT_TELEMETRY_DISABLED=1
RUN npm run build

FROM node:20-alpine AS runner
WORKDIR /app
ENV NODE_ENV=production \
    NEXT_TELEMETRY_DISABLED=1 \
    PORT=3000 \
    HOSTNAME=0.0.0.0

RUN addgroup -S -g 10001 app && adduser -S -u 10001 -G app app
COPY --from=builder /app/public ./public
COPY --from=builder /app/.next/standalone ./
COPY --from=builder /app/.next/static ./.next/static
USER app

EXPOSE 3000
CMD ["node", "server.js"]
