import os, sqlite3
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

DB_PATH = os.getenv("DB_PATH", "/data/cart.db")

def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    with sqlite3.connect(DB_PATH) as con:
        con.execute("""CREATE TABLE IF NOT EXISTS cart_items(
            user_id TEXT NOT NULL,
            product_id INTEGER NOT NULL,
            qty INTEGER NOT NULL,
            PRIMARY KEY(user_id, product_id)
        )""")
init_db()

app = FastAPI(title="Cart Service")

class AddItem(BaseModel):
    product_id: int
    qty: int

@app.get("/health")
def health():
    return {"ok": True}

@app.get("/cart/{user_id}")
def get_cart(user_id: str):
    with sqlite3.connect(DB_PATH) as con:
        cur = con.execute("SELECT product_id, qty FROM cart_items WHERE user_id=? ORDER BY product_id", (user_id,))
        items = [{"product_id": r[0], "qty": r[1]} for r in cur.fetchall()]
        return {"user_id": user_id, "items": items}

@app.post("/cart/{user_id}/items")
def add_item(user_id: str, item: AddItem):
    if item.qty <= 0:
        raise HTTPException(400, "qty must be > 0")
    with sqlite3.connect(DB_PATH) as con:
        con.execute("""INSERT INTO cart_items(user_id, product_id, qty)
                       VALUES(?,?,?)
                       ON CONFLICT(user_id, product_id) DO UPDATE SET qty = qty + excluded.qty""",
                    (user_id, item.product_id, item.qty))
        con.commit()
        return {"added": True}

@app.delete("/cart/{user_id}/items/{product_id}")
def remove_item(user_id: str, product_id: int):
    with sqlite3.connect(DB_PATH) as con:
        cur = con.execute("DELETE FROM cart_items WHERE user_id=? AND product_id=?", (user_id, product_id))
        con.commit()
        if cur.rowcount == 0:
            raise HTTPException(404, "Item not found")
        return {"deleted": True}

@app.delete("/cart/{user_id}")
def clear_cart(user_id: str):
    with sqlite3.connect(DB_PATH) as con:
        con.execute("DELETE FROM cart_items WHERE user_id=?", (user_id,))
        con.commit()
        return {"cleared": True}
