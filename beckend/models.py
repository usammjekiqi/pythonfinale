from pydantic import BaseModel
from typing import Optional

class ProductCreate(BaseModel):
    name: str
    brand: Optional[str] = None
    status: Optional[str] = None
    price: Optional[float] = None

class Product(ProductCreate):
    id: int
