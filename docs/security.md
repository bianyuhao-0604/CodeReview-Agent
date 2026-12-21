# Threat model

ZIP limits constrain compressed and expanded size and entry count. Unsafe paths and special files are rejected. Source code is filtered to registered extensions and credential-like assignments are redacted. Provider prompts treat source as untrusted data. The application is for local single-user operation; custom endpoints require trust.

