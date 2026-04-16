from fastapi import APIRouter, Request

router = APIRouter()


@router.post("/stripe")
async def stripe_webhook(request: Request):
    # Stripe integration — will be configured later
    return {"status": "webhook not configured yet"}
