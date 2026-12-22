# Taskboard benchmark

React + Express + MongoDB task management baseline. Start with `docker compose up --build` and open http://127.0.0.1:4173. Register and log in, create and edit tasks.

Local commands: `pnpm install --frozen-lockfile`, `pnpm build`, `pnpm test`. For integration tests use an **isolated disposable** MongoDB database via MONGO_TEST_URL (the test drops its database). Run `pnpm e2e` after installing Playwright Chromium. The browser test stubs API responses and checks responsive layout and edit form state.

The repair benchmark copies only client/src and server/src, then injects one defect per scenario.

