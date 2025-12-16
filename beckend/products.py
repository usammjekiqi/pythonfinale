from fastapi import APIRouter, Depends, HTTPException
from database import get_db
from models import Product, ProductCreate
from api_key import get_api_key

router = APIRouter(prefix="/products", tags=["Products"])

@router.get("/", response_model=list[Product])
def list_products():
    db = get_db()
    rows = db.execute("SELECT * FROM products ORDER BY id DESC").fetchall()
    db.close()
    return [dict(r) for r in rows]

@router.post("/", response_model=Product, dependencies=[Depends(get_api_key)])
def create_product(p: ProductCreate):
    db = get_db()
    cur = db.execute(
        "INSERT INTO products (name, brand, status, price) VALUES (?, ?, ?, ?)",
        (p.name, p.brand, p.status, p.price)
    )
    db.commit()
    pid = cur.lastrowid
    row = db.execute("SELECT * FROM products WHERE id=?", (pid,)).fetchone()
    db.close()
    return dict(row)

@router.put("/{pid}", dependencies=[Depends(get_api_key)])
def update_product(pid: int, p: ProductCreate):
    db = get_db()
    db.execute(
        "UPDATE products SET name=?, brand=?, status=?, price=? WHERE id=?",
        (p.name, p.brand, p.status, p.price, pid)
    )
    db.commit()
    db.close()
    return {"ok": True}

@router.delete("/{pid}", dependencies=[Depends(get_api_key)])
def delete_product(pid: int):
    db = get_db()
    db.execute("DELETE FROM products WHERE id=?", (pid,))
    db.commit()
    db.close()
    return {"deleted": True}
