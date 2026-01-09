import time
import uuid
import structlog
import random
from fastapi import FastAPI, Request, Response

# 1. SETUP STRUCTURED LOGGING
# Instead of plain text, we output JSON for machines to parse easily.
structlog.configure(
    processors=[
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer() # Output as JSON Wide Events
    ]
)
logger = structlog.get_logger()

app = FastAPI()

@app.middleware("http")
async def wide_event_middleware(request: Request, call_next):
    # 2. UNIVERSAL CONTEXT (The "Trace ID")
    # Every event gets a unique ID to correlate actions across the system.
    request_id = str(uuid.uuid4())
    
    # Start a timer to measure latency (a key metric for wide events)
    start_time = time.perf_counter()
    
    # Create a context-local logger for this specific request
    structlog.contextvars.clear_contextvars()
    structlog.contextvars.bind_contextvars(
        request_id=request_id,
        path=request.url.path,
        method=request.method,
        env="production"
    )

    response = await call_next(request)
    
    # 3. EMIT THE WIDE EVENT AT THE END
    # Instead of logging 'Start' and 'End', we log one giant event with all details.
    duration = time.perf_counter() - start_time
    logger.info(
        "http_request",
        status_code=response.status_code,
        duration_ms=round(duration * 1000, 2),
    )
    
    return response

@app.get("/checkout/{user_id}")
async def checkout(user_id: str, item_id: str):
    # 4. HIGH-CARDINALITY DATA
    # We add UserID and ItemID. In old systems, this was "too much data." 
    # In modern systems, this is how you find exactly who had a bad experience.
    structlog.contextvars.bind_contextvars(
        user_id=user_id,
        item_id=item_id,
        cart_value=random.randint(10, 500),
        feature_flag_new_ui=True
    )
    
    # Simulate work
    time.sleep(random.uniform(0.1, 0.5))
    
    if random.choice([True, False, False]): # Simulate a random failure
        logger.error("checkout_failed", error_reason="insufficient_funds")
        return {"success": False, "error": "Money talk required"}

    return {"success": True}