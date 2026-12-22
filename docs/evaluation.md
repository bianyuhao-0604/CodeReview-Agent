# Evaluation

The demo includes a loop bounds error, a mock hardcoded credential and a maintenance TODO. Run the API tests to confirm the import/retrieval/review/export chain. Real model accuracy, latency and retrieval recall require independent benchmark runs.


## Repair comparison
Run `uv run --project apps/api python evaluation/run_eval.py --repair`. All four strategies use the same scenario injections and configured provider. Blocked results are excluded from success-rate denominators. See data/repair-evaluation for actual artifacts.

See [final evaluation](final-evaluation.md) for the actual 80 Mock attempts, local Qwen diagnostics, the 20-fixture detection checks and target-file retrieval evaluation. The full verified real-model comparison remains blocked by the isolation environment and failed small-scale trials.
