# Security model

Passwords use Argon2. Access/refresh credentials are cryptographically random opaque
tokens; only SHA-256 digests are persisted. Access tokens last 15 minutes; refresh
tokens last seven days and rotate once. Logout revokes the session. User-role or
activation changes revoke that user's sessions. Frontend access tokens stay in
memory; the UI does not yet use refresh tokens to extend sessions automatically.

Backend checks enforce roles and resource ownership. Policy role, employment type,
region, department, effective date, publication and index state are checked before
retrieval and document reads. Historical policies are restricted. All data is
synthetic and sensitive strings matching the basic PII patterns are redacted from
stored questions. No password, token or raw prompt is emitted in request logs.

Sources are untrusted data. Detection rules quarantine common malicious instructions;
they are not a universal injection detector. Exact quote/source validation and
absence of model-selected identities provide additional boundaries. Do not treat
the regex detector alone as a security guarantee.

Current limitations: local per-process rate limiting; no Entra integration; no
distributed limiter; no comprehensive document malware/zip-bomb scanner; no remote
MCP OAuth server; incomplete denied-action audit coverage; no production threat
model review. Prompt/model registries and editable permission management are not
complete. Retention deletes conversations but does not purge original documents.
The application remains bound to localhost for demonstration use.
