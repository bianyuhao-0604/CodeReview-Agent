FROM node:24-bookworm
WORKDIR /runner
RUN npm install -g pnpm@11.25.0
COPY examples/node-mongodb-app/package.json examples/node-mongodb-app/pnpm-lock.yaml examples/node-mongodb-app/pnpm-workspace.yaml ./
RUN pnpm install --frozen-lockfile
ENV PLAYWRIGHT_BROWSERS_PATH=/ms-playwright
RUN pnpm exec playwright install --with-deps chromium
COPY evaluation/acceptance ./acceptance
COPY evaluation/runner.mjs ./runner.mjs
COPY examples/node-mongodb-app/index.html ./index.html
COPY examples/node-mongodb-app/e2e/ui.spec.ts ./browser/ui.spec.ts
COPY evaluation/playwright.config.ts evaluation/vitest.config.ts evaluation/vite.config.ts ./
RUN mkdir -p /runner/work && chmod 755 /runner/work
USER node
ENTRYPOINT ["node","/runner/runner.mjs"]




