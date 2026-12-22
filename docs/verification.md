# Local verification

The initial implementation was validated using the local runtime and installed dependencies. Backend API and unit tests, TypeScript production build, Vitest filter test and a Playwright Mock review workflow on Edge passed. The demo evaluation returned all three expected findings, three merged duplicates and a hit for the expected lookup definition among the five retrieved chunks. The fixed sample is small and deterministic and is only a functional evaluation of the Mock implementation.

Live model validation requires an explicitly supplied model endpoint and credential. CI has been configured locally; hosted execution is pending.


A separate locked uv environment was created from scratch and all 20 backend tests passed there. The pnpm lockfile and uv lockfile are included.

## Provider compatibility update

65 backend tests passed and one explicit live smoke test was skipped. Mock HTTP contract tests cover Chat Completions, Responses, Anthropic Messages and Gemini GenerateContent, including their review-engine workflows, capability mapping, model listing, credential switching and safe errors. TypeScript, Vite build, Vitest and two Playwright flows passed. No live paid model request was made.

## Second-phase implementation
Baseline app TypeScript and Vite build passed. Five domain tests passed, one Mongo integration test skipped because no local MongoDB is configured. Browser responsive/edit workflow passed in Edge. Mock comparison: 16 runs, 16 blocked by unavailable Docker, no verified repair-success measurement. No live paid model request was made.

Final local regression: 77 backend tests passed, one opt-in live model test skipped, Ruff and Mypy passed. Both React builds, the main frontend Vitest test, five benchmark domain tests, three workbench Playwright flows and one baseline Playwright flow passed. The MongoDB integration test was skipped. Docker acceptance remains unverified.

## v0.3.0 final local verification

127 Python tests passed, one opt-in paid provider test skipped. Ruff check/format, Mypy, TypeScript and production build passed. Vitest passed, four Playwright workbench flows passed against the actual single-port launch at 8767. The trusted baseline 14 domain/API checks and five browser checks passed; fixed injections detected 14 of 20 defects, with six MongoDB-dependent cases blocked. RAG target path recall improved from 19/21 to 21/21. Docker CLI/daemon and MongoDB unavailable; container acceptance and full real-model matrix remain unverified. Local Qwen pilots produced 13 failed runs and one blocked candidate; exact conditions and data are in final-evaluation.md.
