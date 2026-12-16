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

## Provider operations\n\nSuper Admin can configure the primary and fallback image backend, toggle providers, and enable automatic failover. Provider credentials are encrypted server-side and never returned by the settings API. Failover is guarded against ambiguous submission timeouts to avoid duplicate jobs. OpenAI image generation must pass the same try-on input/quality validation before being enabled as a production fallback.\n\nSee `docs/PRODUCT_REQUIREMENTS.md` and `docs/SECURITY.md`.