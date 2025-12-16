from fastapi import FastAPI
from products import router
from database import get_db

app = FastAPI(title="Neptun Store API")

@app.on_event("startup")
def init_db():
    db = get_db()
    db.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            brand TEXT,
            status TEXT,
            price REAL
        )
    """)
    db.commit()
    db.close()

app.include_router(router)
