# Security baseline

- Never commit `.env`, API keys, SMTP credentials, Razorpay secrets, provider tokens or signing keys.
- Generate high-entropy API keys, store only hashes and display plaintext once.
- Provider credentials are private server-side secrets, encrypted at rest and never returned to customer APIs.
- Resolve tenant identity from authenticated session/key context, never trust tenant IDs supplied by clients.
- Authorize all job, file and result access against tenant ownership.
- Verify webhook signatures against the unmodified raw body and deduplicate event IDs.
- Represent money in integer paise. Make ledger mutations transactional and immutable.
- Reserve usage before processing and settle/release exactly once.
- Log Menmozhi job IDs and sanitized error codes, not upstream raw payloads or secret-bearing URLs.
- Keep customer images private, use expiring signed URLs and configurable retention/deletion.
- Audit all privileged actions including allocation, pricing, offer, account and image access.
- Production requires TLS, secure headers, rate limits, strict CORS, tested backups and dependency scanning.