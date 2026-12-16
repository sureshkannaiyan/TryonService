# Menmozhi TryOn SaaS

Multi-tenant virtual try-on API platform. Menmozhi is the customer-facing platform; inference providers remain private backend integrations.

## Stack
- Python 3.12 / FastAPI
- PostgreSQL, SQLAlchemy 2, Alembic
- Redis for OTP, queues, rate limits and short-lived state
- RQ workers for asynchronous jobs
- Private object storage for input/output images
- Razorpay recurring subscriptions and payments
- INR wallet ledger using integer paise

## Commercial defaults (editable by Super Admin)

All subscription prices below are ex-GST. GST default is 18%.

| Plan | Monthly price | Yearly price | Allocated hits |
|---|---:|---:|---:|
| Silver | ₹499 | ₹5,689 (5% yearly discount) | 180/month; 2,061/year |
| Gold | ₹999 | ₹11,389 (5% yearly discount) | 361/month; 4,126/year |

Pay-as-you-go minimum top-up: ₹99. These are initial configurable defaults, not fixed commercial guarantees. Customers see hit allocations and balances, never per-hit cost or provider pricing.

## Principles
- Playground and public API use the same try-on service and accounting.
- Three successful free generations per verified account/workspace, shared across API and playground.
- Reserve hits atomically; settle on success; release on eligible failure.
- Keep subscription fees separate from INR hit-wallet movements.
- Provider identity, model names, credentials, URLs, job IDs and raw errors stay private.
- Super Admin manages global and per-tenant pricing, offers, hit allocations, account access, live jobs and generation images/history.

## Provider operations

Super Admin can configure Pruna P-Image-Try-On or OpenAI GPT Image editing as the primary backend, with an optional fallback. Provider credentials are encrypted server-side and never returned by the settings API.

Implemented adapters:
- Pruna: uploads the person and garment images, submits an asynchronous try-on prediction, polls its status and downloads the result.
- OpenAI: submits a synchronous GPT Image edit with the person image first and garment references after it. This is an experimental fallback, not a dedicated try-on model; validate garment fidelity for each profile before production use.
- Connectivity test: OpenAI checks model access without generation. Pruna uploads a synthetic 1x1 test image to validate authentication and file-upload availability; it does not run an image generation.

Automatic failover occurs only after a definitive retryable rejection before generation acceptance. Timeouts and ambiguous upstream errors do not trigger fallback. The accepted provider must be persisted with the job, and polling must continue through that provider.

The shared worker entry points are in `app/services/provider_execution.py`. The public `/v1/tryons` endpoint is still not connected to the full job, asset, wallet and queue pipeline.

The temporary `X-Platform-Admin-Token` authentication is development-only. Replace it with OTP/session-based platform-admin RBAC before public production deployment.
