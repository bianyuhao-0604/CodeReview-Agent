# Security

Local single-user application. Source code is untrusted input. Do not deploy publicly without authentication, TLS, request isolation, rate limiting and endpoint restrictions. API keys are in process memory with one-hour session expiration. Report vulnerabilities privately. Uploaded source is never executed on the host. A supported test profile may execute in the fixed Docker runner after an explicit repair request. See docs/final-security.md for boundaries and unverified runtime controls.


