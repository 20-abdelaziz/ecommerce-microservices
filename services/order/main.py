import os, sqlite3
from datetime import datetime
import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

DB_PATH = os.getenv("DB_PATH", "/data/order.db")
CATALOG_URL = os.getenv("CATALOG_URL", "http://catalog:8000")
CART_URL = os.getenv("CART_URL", "http://cart:8000")

STATUSES = {"PENDING_PAYMENT", "PAID", "SHIPPED"}

def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    with sqlite3.connect(DB_PATH) as con:
        con.execute("""CREATE TABLE IF NOT EXISTS orders(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            status TEXT NOT NULL,
            total REAL NOT NULL,
            created_at TEXT NOT NULL
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS order_items(
            order_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            price REAL NOT NULL,
            qty INTEGER NOT NULL
        )""")
init_db()

app = FastAPI(title="Order Service")

class CreateOrder(BaseModel):
    user_id: str

class UpdateStatus(BaseModel):
    status: str

@app.get("/health")
def health():
    return {"ok": True, "catalog": CATALOG_URL, "cart": CART_URL}

def calc_total(items):
    return round(sum(i["price"] * i["qty"] for i in items), 2)

@app.post("/orders")
async def create_order(payload: CreateOrder):
    # 1) get cart
    async with httpx.AsyncClient(timeout=10) as client:
        cart_res = await client.get(f"{CART_URL}/cart/{payload.user_id}")
    if cart_res.status_code != 200:
        raise HTTPException(400, "Failed to read cart")
    cart = cart_res.json()
    if not cart.get("items"):
        raise HTTPException(400, "Cart is empty")

    # 2) enrich items with product details from catalog
    enriched = []
    async with httpx.AsyncClient(timeout=10) as client:
        for it in cart["items"]:
            pid = it["product_id"]
            qty = it["qty"]
            p_res = await client.get(f"{CATALOG_URL}/products/{pid}")
            if p_res.status_code != 200:
                raise HTTPException(400, f"Product {pid} not found in catalog")
            p = p_res.json()
            enriched.append({"product_id": pid, "name": p["name"], "price": float(p["price"]), "qty": int(qty)})

    total = calc_total(enriched)
    created_at = datetime.utcnow().isoformat()

    # 3) save order + items
    with sqlite3.connect(DB_PATH) as con:
        cur = con.execute(
            "INSERT INTO orders(user_id,status,total,created_at) VALUES(?,?,?,?)",
            (payload.user_id, "PENDING_PAYMENT", total, created_at)
        )
        oid = cur.lastrowid
        for it in enriched:
            con.execute(
                "INSERT INTO order_items(order_id,product_id,name,price,qty) VALUES(?,?,?,?,?)",
                (oid, it["product_id"], it["name"], it["price"], it["qty"])
            )
        con.commit()

    # 4) clear cart after creating order
    async with httpx.AsyncClient(timeout=10) as client:
        await client.delete(f"{CART_URL}/cart/{payload.user_id}")

    return {"id": oid, "user_id": payload.user_id, "status": "PENDING_PAYMENT", "total": total, "created_at": created_at}

@app.get("/orders")
def list_orders():
    with sqlite3.connect(DB_PATH) as con:
        cur = con.execute("SELECT id,user_id,status,total,created_at FROM orders ORDER BY id DESC")
        return [{"id": r[0], "user_id": r[1], "status": r[2], "total": r[3], "created_at": r[4]} for r in cur.fetchall()]

@app.get("/orders/{order_id}")
def get_order(order_id: int):
    with sqlite3.connect(DB_PATH) as con:
        cur = con.execute("SELECT id,user_id,status,total,created_at FROM orders WHERE id=?", (order_id,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(404, "Order not found")
        items_cur = con.execute("SELECT product_id,name,price,qty FROM order_items WHERE order_id=?", (order_id,))
        items = [{"product_id": r[0], "name": r[1], "price": r[2], "qty": r[3]} for r in items_cur.fetchall()]
        return {"id": row[0], "user_id": row[1], "status": row[2], "total": row[3], "created_at": row[4], "items": items}

@app.patch("/orders/{order_id}/status")
def update_status(order_id: int, payload: UpdateStatus):
    if payload.status not in STATUSES:
        raise HTTPException(400, f"Invalid status. Use one of: {sorted(list(STATUSES))}")
    with sqlite3.connect(DB_PATH) as con:
        cur = con.execute("UPDATE orders SET status=? WHERE id=?", (payload.status, order_id))
        con.commit()
        if cur.rowcount == 0:
            raise HTTPException(404, "Order not found")
    return {"updated": True, "id": order_id, "status": payload.status}
