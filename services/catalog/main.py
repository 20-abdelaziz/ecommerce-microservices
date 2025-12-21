import os, sqlite3
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

DB_PATH = os.getenv("DB_PATH", "/data/catalog.db")

def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    with sqlite3.connect(DB_PATH) as con:
        con.execute("""CREATE TABLE IF NOT EXISTS products(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            price REAL NOT NULL
        )""")
init_db()

app = FastAPI(title="Catalog Service")

class ProductIn(BaseModel):
    name: str
    price: float

@app.get("/health")
def health():
    return {"ok": True}

@app.get("/products")
def list_products():
    with sqlite3.connect(DB_PATH) as con:
        cur = con.execute("SELECT id,name,price FROM products ORDER BY id DESC")
        return [{"id": r[0], "name": r[1], "price": r[2]} for r in cur.fetchall()]

@app.post("/products")
def create_product(p: ProductIn):
    with sqlite3.connect(DB_PATH) as con:
        cur = con.execute("INSERT INTO products(name,price) VALUES(?,?)", (p.name, p.price))
        con.commit()
        return {"id": cur.lastrowid, "name": p.name, "price": p.price}

@app.get("/products/{pid}")
def get_product(pid: int):
    with sqlite3.connect(DB_PATH) as con:
        cur = con.execute("SELECT id,name,price FROM products WHERE id=?", (pid,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(404, "Product not found")
        return {"id": row[0], "name": row[1], "price": row[2]}

@app.put("/products/{pid}")
def update_product(pid: int, p: ProductIn):
    with sqlite3.connect(DB_PATH) as con:
        cur = con.execute("UPDATE products SET name=?,price=? WHERE id=?", (p.name, p.price, pid))
        con.commit()
        if cur.rowcount == 0:
            raise HTTPException(404, "Product not found")
        return {"id": pid, "name": p.name, "price": p.price}

@app.delete("/products/{pid}")
def delete_product(pid: int):
    with sqlite3.connect(DB_PATH) as con:
        cur = con.execute("DELETE FROM products WHERE id=?", (pid,))
        con.commit()
        if cur.rowcount == 0:
            raise HTTPException(404, "Product not found")
        return {"deleted": True}
