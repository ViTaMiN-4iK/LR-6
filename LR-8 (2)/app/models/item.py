from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class Item:
    """Модель предмета/товара"""
    id: int
    name: str
    description: Optional[str]
    price: float
    quantity: int
    category: str
    status: str
    created_at: datetime
    updated_at: Optional[datetime] = None