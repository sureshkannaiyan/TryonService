# Product requirements

## Product boundary
Menmozhi TryOn is a multi-tenant virtual try-on platform. Public APIs, SDKs, docs, dashboards and webhooks use Menmozhi branding only. Provider identity and credentials are private backend implementation details.

## Tenancy and identity
- Verified users may own a personal workspace and belong to organization workspaces.
- Roles: platform super admin, tenant owner, tenant admin, developer, billing manager and analyst.
- Every tenant-owned record is tenant-scoped; enforce checks in services and queries, with PostgreSQL RLS as defence-in-depth.
- Passwordless email OTP initially. Suggested defaults: 6 digits, five-minute TTL, five attempts, 60-second resend cooldown.
- Tenant-scoped API keys are high entropy, shown once, stored as hashes, revocable and permission-scoped.

## Try-on jobs and images
- Playground and external API call the same application service.
- Asynchronous job submission returns only Menmozhi job IDs and Menmozhi status URLs.
- Store person, garment and result images privately under tenant-scoped object prefixes with short-lived signed URLs.
- Validate MIME type, file size, dimensions and decode safety; normalize EXIF orientation and color mode.
- Retention/deletion policy is configurable. Images are not used for model training without explicit opt-in.
- Never expose upstream provider names, model names, URLs, credentials, job IDs or raw errors.
- Idempotency prevents duplicate jobs/charges. Eligible provider/system failures release reserved hits.

## Free allowance
Three successful free generations per verified account/workspace lifetime, shared across playground and API. API key rotation does not reset eligibility. Reserve atomically, consume only on success, release on eligible failure. Apply reasonable account/IP rate limits without treating shared IP as proof of abuse.

## INR hit accounting
- All money is integer paise; never use floating-point currency arithmetic.
- Customer-facing plans show hits, not per-hit cost.
- Internal hit weights can vary by profile, garment count and processing configuration.
- Super Admin-only rate cards map work profiles to internal cost and hit consumption.
- Immutable ledger records grants, reservations, settlements, releases, adjustments and expiry.
- Balance mutation and job settlement are atomic and idempotent.
- Subscription fee payment is separate from wallet credit. Allocate plan hits only after verified payment.
- Track source, reference, actor, reason, expiry and balance snapshots.

## Plans, tax and offers
Initial configurable prices (ex-GST): Silver ₹499 monthly / ₹5,689 yearly; Gold ₹999 monthly / ₹11,389 yearly. Yearly price applies 5% discount. Initial hit allocations: Silver 180 monthly / 2,061 yearly; Gold 361 monthly / 4,126 yearly. Subscription GST default 18%. Pay-as-you-go minimum wallet top-up ₹99.

Super Admin must be able to:
- Increase/decrease monthly/yearly plan prices; schedule versioned changes with effective dates.
- Preserve accepted existing subscription terms unless proper customer consent is obtained for changes.
- Edit global hit allocations and override allocations per tenant.
- Create offers for all tenants, selected tenants or one tenant; plan/cycle restrictions; percentage or fixed discounts; start/end dates, redemption caps, and one-time/recurring duration.
- Configure tax rate with audit trail/effective date.
- Enable/disable tenants, adjust/bonus/deduct hits with reason, suspend/revoke API keys.
- Inspect live jobs, all generation images/history, usage, internal provider cost, revenue and margin.

Customer portal shows plan, validity, renewal date, allocated/used/remaining hits, own generation history/images, payments and GST invoices. Never show per-hit prices, internal provider cost or provider identity.

## Razorpay subscriptions
- Use central Menmozhi Razorpay merchant account.
- Recurring monthly/yearly charges require customer mandate/authorization.
- Renewal date should follow subscription start date subject to Razorpay schedule semantics and month-end edge cases.
- Verify webhook signatures on raw request body; process idempotently and reconcile status server-side.
- Handle failed payments, retries, reminders, grace period, suspension, cancellation, upgrade/downgrade and refunds.
- GST invoice fields/tax treatment require accountant review before production.

## Super Admin monitoring
Live monitor: queued/processing/succeeded/failed counts; tenant, user, Menmozhi job ID, timestamps, duration, profile, hits reserved/settled, inputs/outputs, sanitized failure category and private provider cost. Audit all privileged actions. Tenant views restricted to own data.

## Security and privacy
- Secrets only through deployment environment/secret manager; never commit credentials.
- Encrypt provider credentials at rest; redact logs.
- HTTPS, secure cookies, CSRF protections where applicable, strict CORS, request size limits, rate limits and SSRF-safe remote image handling.
- Every job/image/result access must enforce tenant ownership.
- Explicit photo consent, retention/deletion controls, and no training use without explicit opt-in.

## AI provider configuration and failover
- Super Admin can configure and enable/disable the supported image-generation backends from the platform dashboard.
- Initial selectable backends: OpenAI image generation (configured model identifier) and Pruna try-on.
- Super Admin selects a primary backend, optional fallback backend, and whether automatic failover is enabled.
- Credentials are submitted only to the backend, encrypted at rest using a dedicated Fernet key, never returned by settings APIs, and never shown to tenants.
- Dashboard displays credential-configured state, enabled state, last health check and sanitized health status; it never displays secret values.
- Provider configuration changes are audited and take effect for new jobs. Jobs already accepted by a backend continue polling that same backend.
- Health checks use a lightweight provider-specific validation request where supported. Do not send customer photos merely to test connectivity.
- Automatic fallback is allowed only when the primary is confirmed unavailable before accepting a generation request, or when a definitive retryable failure proves no job was accepted. An ambiguous timeout after submission must be reconciled before retrying to avoid duplicate generation and duplicate hit settlement.
- Both adapters must satisfy the same Menmozhi provider interface and compatible image/profile requirements before being selectable for that profile.
- OpenAI image generation and a purpose-built virtual try-on endpoint are not automatically interchangeable. The OpenAI adapter must be implemented and validated with the same person/garment input contract and acceptable apparel fidelity before enabling it as fallback for production traffic.
- Provider names, model identifiers, health diagnostics and failover controls are visible only to Super Admin. Customer APIs, webhooks and tenant dashboard remain provider-neutral.
- The temporary bootstrap admin-token endpoint is for initial development only; replace it with OTP/session-based platform-admin RBAC before public production deployment.


## Provider adapter implementation notes
- Pruna uses the documented file-upload endpoint, asynchronous prediction submission, prediction status endpoint and delivery URL. Uploaded input files are sent as bytes; the application must apply its image normalization and size limits before calling the adapter.
- OpenAI uses the Images Edits endpoint with the person image first and garment references as subsequent images. This adapter is synchronous and returns the completed image bytes immediately.
- OpenAI GPT Image editing is not contractually equivalent to a dedicated virtual try-on model. Keep it marked experimental until apparel fidelity, identity preservation, color/pattern accuracy and supported category behavior are evaluated.
- A connectivity test must not generate an image. OpenAI checks model metadata; Pruna uploads only a synthetic 1x1 image to verify credential acceptance and upload availability.
- Persist the actual selected provider on every accepted job. Poll using that stored provider, not the current global primary setting.
- Automatic failover is permitted only for a definitive retryable rejection with explicit confirmation that no generation was accepted. Timeouts, connection drops during submission and ambiguous server errors must remain in an indeterminate/reconciliation state.
- The provider execution helper is available to the worker/service layer. The public submission endpoint remains disabled until API-key authentication, tenant asset ownership, wallet reservation, idempotency, durable queueing and result storage are integrated.
