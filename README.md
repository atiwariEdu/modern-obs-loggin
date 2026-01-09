# Wide Events Demo: FastAPI Structured Logging Inspired by "Logging Sucks"

This is a minimal FastAPI demo project implementing **wide events** (also known as canonical log lines) for structured logging.

Instead of scattering multiple plain-text or semi-structured log lines throughout a request handler, this app emits **exactly one rich, high-dimensional JSON event per HTTP request**. This single event contains:
- Universal request context (request ID, path, method, duration, status code)
- Service metadata (service name, version, region)
- High-cardinality business data (user ID, item ID, cart details, feature flags, payment info)
- Error details (if the request fails)

All context is bound progressively during the request lifecycle using `structlog.contextvars`, and the wide event is logged only once at the end via middleware.

## Inspiration

This project is directly inspired by the excellent blog post:

**["Logging Sucks - Your Logs Are Lying To You"](https://loggingsucks.com/?ref=dailydev)**  
by Boris Tane (published December 2024)

The article makes a compelling case that traditional logging practices are broken in modern distributed systems:
- Multiple fragmented log lines per request make correlation and debugging painful
- Lack of business context forces engineers to guess or add temporary debug logs
- String-based searching is fragile and slow

The solution proposed is **wide events**: one structured, high-dimensionality log line per request per service, enriched with as much useful context as possible (including high-cardinality fields like user IDs that old-school wisdom warned against).

Key principles from the post applied here:
- Use structured JSON logging (`structlog`)
- Emit **exactly one event** per request
- Enrich with **high-cardinality** and **high-dimensional** data early in the handler
- Include errors in the main event (no separate error logs)
- Measure and include latency
- Universal correlation via `request_id`

The blog also recommends tail sampling for production cost control (not implemented in this demo) and using queryable backends like ClickHouse.

## How to Run

This project uses `uv` for fast, reproducible dependency management.

```bash
# Install dependencies from lockfile (recommended)
uv sync

# Or, if you don't have a lockfile yet:
uv pip install fastapi uvicorn structlog

# Run the app
uv run uvicorn main:app --reload
```

(Replace `main.py` with whatever you name the file.)

## Example Endpoint

`GET /checkout/{user_id}?item_id=abc123`

- Simulates a checkout process
- Randomly succeeds or fails (simulating payment decline)
- Adds fake business context like cart value, subscription tier, payment provider, etc.

## Sample Log Output (Success)

```json
{
  "timestamp": "2026-01-08T23:21:45.123456Z",
  "level": "info",
  "event": "request_completed",
  "request_id": "a1b2c3d4-...",
  "path": "/checkout/user_123",
  "method": "GET",
  "env": "production",
  "service": "checkout-service",
  "version": "1.0.0",
  "region": "us-west-2",
  "status_code": 200,
  "duration_ms": 312.45,
  "outcome": "success",
  "user_id": "user_123",
  "user_subscription": "premium",
  "user_account_age_days": 365,
  "item_id": "item_456",
  "cart_id": "e5f6g7h8-...",
  "cart_item_count": 4,
  "cart_value": 299,
  "cart_coupon_applied": null,
  "feature_flag_new_ui": true,
  "payment_method": "card",
  "payment_provider": "stripe"
}
```

On failure, the same event includes an `error` object with details like type, code, message, and provider-specific info.

## Why This Matters

With wide events, you can:
- Instantly find all requests for a specific user
- Calculate error rates by subscription tier or payment provider
- Spot latency regressions for high-value carts
- Debug incidents in seconds instead of hours

All without adding temporary print statements or grepping through log chaos.

Thanks to Boris Tane for the inspiration — go read the full post! It's a game-changer for anyone dealing with production observability.