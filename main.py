import time
import uuid
import structlog
import random
from fastapi import FastAPI, Request

structlog.configure(
    processors=[
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer()
    ]
)
logger = structlog.get_logger()

app = FastAPI()

@app.middleware("http")
async def wide_event_middleware(request: Request, call_next):
    request_id = str(uuid.uuid4())
    start_time = time.perf_counter()

    structlog.contextvars.clear_contextvars()
    structlog.contextvars.bind_contextvars(
        request_id=request_id,
        path=request.url.path,
        method=request.method,
        env="production",
        service="checkout-service",       
        version="1.0.0",                  
        region="us-west-2",
    )

    response = await call_next(request)

    duration = time.perf_counter() - start_time

    # Bind response/outcome data
    structlog.contextvars.bind_contextvars(
        status_code=response.status_code,
        duration_ms=round(duration * 1000, 2),
        outcome="success" if response.status_code < 400 else "error"
    )

    # Log the single wide event with ALL bound context
    logger.info("request_completed")  # Or just logger.info({}) with event as a field

    return response

@app.get("/checkout/{user_id}")
async def checkout(user_id: str, item_id: str):
    # Enrich with high-dimensional business context (no logs here!)
    structlog.contextvars.bind_contextvars(
        user_id=user_id,
        user_subscription="premium",              
        user_account_age_days=365,
        item_id=item_id,
        cart_id=str(uuid.uuid4()),
        cart_item_count=random.randint(1, 10),
        cart_value=random.randint(10, 500),
        cart_coupon_applied=None,
        feature_flag_new_ui=True,
        payment_method="card",
        payment_provider="stripe"
    )

    time.sleep(random.uniform(0.1, 0.5))

    if random.choice([True, False, False]):  # Simulate failure
        structlog.contextvars.bind_contextvars(
            error_type="PaymentError",
            error_code="card_declined",
            error_message="Card declined by issuer",
            error_retriable=False,
            error_provider_code="insufficient_funds"
        )
        return {"success": False, "error": "Money talk required"}, 402

    return {"success": True}