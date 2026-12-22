# Final security review

| Surface | Implemented control | Local verification |
|---|---|---|
| API keys | Memory-only session; endpoint switching clears credentials; response/log redaction | Provider and session tests |
| Zip paths | Size/count/ratio caps, reject traversal/symlinks and secret files | Ingestion security tests |
| Patch | Existing paths only, unique exact context, size cap, reject redacted edits and protected test/fixture files | Patch, path, uploaded-project tests |
| Model output | Schema validation, source-as-data instructions, explicit tool allowlist; no shell tools | Contract and tool boundary tests |
| Execution | fixed Docker commands, owned containers/network, no host Docker socket or production credentials; uploading never executes on host | Command structure and blocked-state tests; Docker runtime unverified |
| Result | Initial expected acceptance failure and positive final pass count required for benchmark verified | Verifier state and unrelated-failure tests |
| Lifecycle | bounded concurrency, iteration/token/time budgets, retries, cancellation and interrupted-task recovery | Unit/API tests |
| Privacy | data, model weights, dependencies, credentials, DBs and reports ignored by Git; uploaded repair history removed with project | Git checks and deletion API test |

Container isolation reduces host exposure but is not a hostile-code security proof. A malicious program may attempt to manipulate its own test process; independent trusted validation, stronger VM isolation, authentication, rate limiting and restricted service deployment are necessary before public use. Internal Docker networking is limited to the disposable Mongo service and no published ports; verify daemon policies in the actual environment. Uploaded user-provided tests do not independently establish natural-language correctness.

