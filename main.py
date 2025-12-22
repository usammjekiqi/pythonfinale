# main.py
from fastapi import FastAPI
from routers.products import router as products_router
from database import create_database

app = FastAPI(title="Neptun-scraper API")

# Ensure DB exists
create_database()

# include routers
app.include_router(products_router)

@app.get("/")
def root():
    return {"message": "Neptun API running"}
