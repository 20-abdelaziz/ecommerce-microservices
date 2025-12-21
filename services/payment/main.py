import os
import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

ORDER_URL = os.getenv("ORDER_URL", "http://order:8000")

app = FastAPI(title="Payment Service")

class PayIn(BaseModel):
    order_id: int

@app.get("/health")
def health():
    return {"ok": True, "order_url": ORDER_URL}

@app.post("/pay")
async def pay(payload: PayIn):
    async with httpx.AsyncClient(timeout=10) as client:
        res = await client.patch(
            f"{ORDER_URL}/orders/{payload.order_id}/status",
            json={"status": "PAID"}
        )
    if res.status_code != 200:
        raise HTTPException(400, f"Failed to update order status: {res.text}")
    return {"paid": True, "order_id": payload.order_id, "status": "PAID"}
